#!/opt/homebrew/opt/python@3.11/libexec/bin/python3
"""
Resumen diario minimalista para Hermes Agent.
- Eliminado: debug en ~/Downloads.
- Eliminado: escritura de resumen-YYYY-MM-DD.md en hermes/resumenes/.
- Solo imprime el resumen (o fallback) a stdout para que el cron lo envíe a Telegram.
"""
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
THINK_BLOCK_RE = re.compile(r"", re.DOTALL | re.IGNORECASE)

BASE_DIR = Path.home() / "Documents" / "dotfiles" / "hermes"
RESUMENES_DIR = BASE_DIR / "resumenes"


def normalizar_resumen(texto: str) -> str:
    """Valida y limpia el resumen generado por el modelo."""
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


def cargar_contexto() -> str:
    """Carga los últimos 8 resúmenes de hermes/resumenes/ como contexto."""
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
    """Construye el payload para el modelo MLX local."""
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
    """Extrae posibles candidatos de resumen desde la respuesta del modelo."""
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
    """Resumen fallback cuando el modelo no devuelve formato válido."""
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
    """Ejecuta el flujo principal: contexto → modelo → validación → print."""
    now = datetime.now()
    fecha = now.strftime("%Y-%m-%d")

    texto = cargar_contexto()
    payload = construir_payload(texto)

    try:
        with httpx.Client(
            timeout=httpx.Timeout(connect=10.0, read=290.0, write=10.0, pool=5.0)
        ) as client:
            resp = client.post(MLX_URL, json=payload)
            resp.raise_for_status()
            data = resp.json()
    except Exception as e:
        # Sin debug: solo fallback a stdout
        print(fallback())
        return 2

    for candidato in extraer_candidatos(data):
        valido = normalizar_resumen(candidato)
        if valido:
            salida = valido.strip() + "\n"
            # Sin escritura en resumenes/: solo imprimir
            print(salida)
            return 0

    # Sin debug: solo fallback a stdout
    print(fallback())
    return 2


if __name__ == "__main__":
    sys.exit(main())
