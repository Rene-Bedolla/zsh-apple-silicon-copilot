#!/opt/homebrew/opt/python@3.11/libexec/bin/python3
from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path

import httpx

MLX_URL = "http://127.0.0.1:8000/v1/chat/completions"
DEFAULT_MODEL_ID = "mlx-community/Qwen3.5-4B-OptiQ-4bit"
REQUIRED_HEADERS = ["## Resumen general", "## Puntos clave", "## Acciones sugeridas"]
THINK_BLOCK_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)

BASE_DIR = Path.home() / "Documents" / "dotfiles" / "hermes"
RESUMENES_DIR = BASE_DIR / "resumenes"
DOWNLOADS_DIR = Path.home() / "Downloads"
DEBUG_PREFIX = "resumendiario_debug"


def normalizar_resumen(texto: str) -> str:
    if not texto:
        return ""

    limpio = str(texto).strip()
    limpio = THINK_BLOCK_RE.sub("", limpio)
    limpio = re.sub(r"</?think>", "", limpio, flags=re.IGNORECASE).strip()

    if not limpio or "ERROR_FORMATO" in limpio:
        return ""

    if all(header in limpio for header in REQUIRED_HEADERS):
        return limpio

    return ""


def guardar_debug(nombre: str, contenido: str) -> Path:
    DOWNLOADS_DIR.mkdir(parents=True, exist_ok=True)
    ruta = DOWNLOADS_DIR / nombre
    ruta.write_text(contenido, encoding="utf-8")
    return ruta


def cargar_contexto() -> str:
    RESUMENES_DIR.mkdir(parents=True, exist_ok=True)

    archivos = sorted(
        RESUMENES_DIR.glob("*.md"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )[:8]

    bloques = []
    for archivo in archivos:
        try:
            contenido = archivo.read_text(encoding="utf-8")[:12000]
            bloques.append(f"\n\n--- ARCHIVO: {archivo.name} ---\n{contenido}")
        except Exception:
            continue

    if not bloques:
        return "Texto de prueba: resumen diario de ejemplo. El script debe generar 3 secciones con máximo 3 viñetas cada una."

    return "".join(bloques)[:60000]


def construir_payload(texto: str) -> dict:
    instruccion = (
        "Eres un asistente ejecutivo. Responde solo en español. "
        "No muestres razonamiento interno, análisis, pasos, borradores, ni 'Thinking Process'. "
        "No incluyas explicaciones previas, metatexto, ni secciones extra. "
        "Devuelve únicamente el resumen final con exactamente estas tres secciones y en este orden:\n"
        "## Resumen general\n"
        "## Puntos clave\n"
        "## Acciones sugeridas\n"
        "Cada sección debe tener máximo 3 viñetas. "
        "Si no puedes cumplir esto, responde solo: ERROR_FORMATO"
    )

    return {
        "model": DEFAULT_MODEL_ID,
        "messages": [
            {"role": "system", "content": instruccion},
            {"role": "user", "content": texto + "\n\n/no_think"},
        ],
        "max_tokens": 1400,
        "temperature": 0.0,
        "top_p": 0.8,
        "presence_penalty": 0.0,
        "frequency_penalty": 0.0,
        "stream": False,
        "chat_template_kwargs": {"enable_thinking": False},
    }


def extraer_candidatos(data: dict) -> list[str]:
    choice = (data.get("choices") or [{}])[0]
    msg = choice.get("message") or {}

    return [
        msg.get("content", ""),
        msg.get("reasoning", ""),
        choice.get("text", ""),
        data.get("output", ""),
        data.get("content", ""),
        json.dumps(msg, ensure_ascii=False),
        json.dumps(choice, ensure_ascii=False),
    ]


def fallback() -> str:
    return (
        "## Resumen general\n"
        "- No se pudo obtener un resumen final válido.\n\n"
        "## Puntos clave\n"
        "- El modelo devolvió formato inconsistente o razonamiento interno.\n"
        "- La sanitización descartó la salida no válida.\n\n"
        "## Acciones sugeridas\n"
        "- Reintentar con menos contexto o un modelo más estable.\n"
        "- Probar temporalmente otro modelo local."
    )


def main() -> int:
    now = datetime.now()
    stamp = now.strftime("%Y%m%dT%H%M%S")
    fecha = now.strftime("%Y-%m-%d")

    texto = cargar_contexto()
    guardar_debug(f"{DEBUG_PREFIX}_{stamp}_input.txt", texto)

    payload = construir_payload(texto)
    guardar_debug(
        f"{DEBUG_PREFIX}_{stamp}_payload.json",
        json.dumps(payload, ensure_ascii=False, indent=2),
    )

    try:
        with httpx.Client(
            timeout=httpx.Timeout(connect=10.0, read=290.0, write=10.0, pool=5.0)
        ) as client:
            resp = client.post(MLX_URL, json=payload)
            resp.raise_for_status()
            data = resp.json()
    except Exception as e:
        guardar_debug(f"{DEBUG_PREFIX}_{stamp}_error.txt", repr(e))
        print(fallback())
        return 2

    guardar_debug(
        f"{DEBUG_PREFIX}_{stamp}_response.json",
        json.dumps(data, ensure_ascii=False, indent=2),
    )

    for candidato in extraer_candidatos(data):
        valido = normalizar_resumen(candidato)
        if valido:
            salida = valido.strip() + "\n"
            ruta_resumen = RESUMENES_DIR / f"resumen-{fecha}.md"
            ruta_resumen.write_text(salida, encoding="utf-8")
            print(salida)
            return 0

    guardar_debug(
        f"{DEBUG_PREFIX}_{stamp}_invalid_preview.txt",
        json.dumps(data, ensure_ascii=False, indent=2)[:12000],
    )
    print(fallback())
    return 2


if __name__ == "__main__":
    sys.exit(main())
