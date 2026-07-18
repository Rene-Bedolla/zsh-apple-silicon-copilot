#!/usr/bin/env python3
"""
chat_qwen.py

Wrapper simple para conversar con Qwen3.5 vía HTTP contra el servidor MLX,
limpiando solo bloques <think> y etiquetas, pero sin borrar el contenido
principal aunque el modelo incluya "Thinking Process:".

Se usa desde el alias/conversar en Zsh en lugar de mlx_lm.chat directo.
"""

from __future__ import annotations

import argparse
import re

import httpx

MLX_URL = "http://localhost:8000/v1/chat/completions"
DEFAULT_MODEL_ID = "mlx-community/Qwen3.5-4B-OptiQ-4bit"

# Solo limpiamos <think>...</think> y etiquetas sueltas.
_RE_THINK = re.compile(r"<think>.*?</think>", re.DOTALL)


def limpiar_texto(texto: str) -> str:
    """
    Elimina bloques <think>...</think> y etiquetas sueltas,
    pero deja intacto el resto del contenido (incluyendo cualquier
    texto que el modelo envíe como respuesta final).
    """
    t = texto or ""
    t = _RE_THINK.sub("", t)
    t = t.replace("<think>", "").replace("</think>", "")
    return t.strip()


def construir_system_msg() -> str:
    return (
        "Responde SIEMPRE en español. "
        "No muestres tu razonamiento interno en etiquetas <think>. "
        "Devuelve solo la respuesta final para el usuario, en texto claro."
    )


def solicitar_respuesta(
    pregunta: str,
    *,
    max_tokens: int,
    temperature: float,
    top_p: float,
    model_id: str = DEFAULT_MODEL_ID,
) -> str:
    system_msg = construir_system_msg()

    messages = [
        {"role": "system", "content": system_msg},
        # El sufijo /no_think sirve para modelos compatibles; si no,
        # simplemente se ignora.
        {"role": "user", "content": pregunta.strip() + "\n\n/no_think"},
    ]

    payload = {
        "model": model_id,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "top_p": top_p,
    }

    try:
        with httpx.Client(
            timeout=httpx.Timeout(connect=10.0, read=300.0, write=10.0, pool=5.0)
        ) as client:
            resp = client.post(MLX_URL, json=payload)
            resp.raise_for_status()
            data = resp.json()
    except Exception as e:
        return (
            f"⚠️ Error al contactar el servidor MLX en :8000: {e}\n"
            "Verifica que el servidor esté activo (hermes-mlx-start / mlx-server-start.sh)."
        )

    choice = (data.get("choices") or [{}])[0]
    msg = choice.get("message") or {}

    contenido = limpiar_texto(msg.get("content", ""))

    if not contenido:
        # Fallbacks por si el modelo mete contenido útil en otros campos
        razonamiento = limpiar_texto(msg.get("reasoning", ""))
        if razonamiento:
            contenido = razonamiento
        else:
            contenido = limpiar_texto(str(msg))

    return contenido or "⚠️ No se obtuvo contenido utilizable de Qwen3.5."


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Chat simple con Qwen3.5 vía MLX."
    )
    parser.add_argument(
        "--modo",
        choices=["rapido", "codigo", "max", "creativo", "preciso"],
        default="rapido",
        help="Perfil de uso del modelo.",
    )
    args = parser.parse_args()

    # Mapear modos a parámetros
    if args.modo == "rapido":
        max_tokens = 1000
        temperature = 0.6
        top_p = 0.9
    elif args.modo == "codigo":
        max_tokens = 2000
        temperature = 0.4
        top_p = 0.85
    elif args.modo == "max":
        max_tokens = -1
        temperature = 0.6
        top_p = 0.9
    elif args.modo == "creativo":
        max_tokens = 2000
        temperature = 0.8
        top_p = 0.95
    elif args.modo == "preciso":
        max_tokens = 2000
        temperature = 0.3
        top_p = 0.7
    else:
        max_tokens = 1000
        temperature = 0.6
        top_p = 0.9

    print("")
    print("  Modo:", args.modo)
    print("  Escribe tu pregunta. Ctrl+D para salir.")
    print("")

    # REPL simple con prompt claro
    while True:
        try:
            pregunta = input(">> ").strip()
        except EOFError:
            print("\n  📴 Fin de la sesión con Qwen3.5.")
            break

        if not pregunta:
            continue

        respuesta = solicitar_respuesta(
            pregunta,
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=top_p,
        )
        print("")
        print(respuesta)
        print("")
