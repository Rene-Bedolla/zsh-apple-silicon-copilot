#!/usr/bin/env python3
"""
Skill: resumen_texto
Genera un resumen estructurado usando el modelo local MLX (Qwen3.5).
Ajustado para desactivar el bloque <think> nativo de Qwen3.5 vía
chat_template_kwargs, y para blindar el parseo contra razonamiento
que se filtre en el contenido.
"""
from __future__ import annotations
import re
from typing import Optional

import httpx

from .base import Skill

MLX_URL = "http://localhost:8000/v1/chat/completions"
DEFAULT_MODEL_ID = "mlx-community/Qwen3.5-4B-OptiQ-4bit"

THINK_BLOCK_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
REQUIRED_HEADERS = ["## Resumen general", "## Puntos clave", "## Acciones sugeridas"]


def _normalizar_resumen(texto: str) -> str:
    """Limpia razonamiento residual y valida estructura mínima."""
    if not texto:
        return ""
    limpio = THINK_BLOCK_RE.sub("", str(texto)).strip()
    # Por si quedó un </think> colgante sin apertura (bug conocido de Qwen3.5
    # cuando thinking se corta a mitad de generación).
    limpio = re.sub(r"</?think>", "", limpio, flags=re.IGNORECASE).strip()
    if not limpio or "ERROR_FORMATO" in limpio:
        return ""
    if not all(header in limpio for header in REQUIRED_HEADERS):
        return ""
    return limpio


class ResumenTextoSkill(Skill):
    name = "resumen_texto"
    description = "Genera un resumen estructurado de un texto largo usando el modelo local MLX."

    async def run(
        self,
        input_text: str,
        *,
        max_tokens: int = 1400,  # margen extra por si el server ignora enable_thinking
        modelo_id: Optional[str] = None,
        extra_instrucciones: str = "",
    ) -> str:
        texto = input_text.strip()
        if not texto:
            return "No se proporcionó texto para resumir."

        model_id = modelo_id or DEFAULT_MODEL_ID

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

        if extra_instrucciones:
            instruccion += "\n" + extra_instrucciones.strip()

        messages = [
            {"role": "system", "content": instruccion},
            # Se deja /no_think como respaldo legado; el control real es
            # chat_template_kwargs.enable_thinking abajo.
            {"role": "user", "content": texto + "\n\n/no_think"},
        ]

        payload = {
            "model": model_id,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": 0.0,
            "top_p": 0.8,
            "presence_penalty": 0.0,
            "frequency_penalty": 0.0,
            "stream": False,
            # Parámetro estándar OpenAI-compatible para chat templates Qwen3.x
            # que soportan thinking toggle (vLLM, SGLang, mlx-lm >= reciente).
            "chat_template_kwargs": {"enable_thinking": False},
        }

        async with httpx.AsyncClient(
            timeout=httpx.Timeout(connect=10.0, read=290.0, write=10.0, pool=5.0)
        ) as client:
            resp = await client.post(MLX_URL, json=payload)
            resp.raise_for_status()
            data = resp.json()

        choice = (data.get("choices") or [{}])[0]
        msg = choice.get("message") or {}

        candidatos = [
            msg.get("content", ""),
            choice.get("text", ""),
            msg.get("reasoning", ""),
            data.get("output", ""),
            data.get("content", ""),
            str(msg),
            str(choice),
            str(data),
        ]

        for candidato in candidatos:
            texto_valido = _normalizar_resumen(candidato)
            if texto_valido:
                return texto_valido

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


SkillClass = ResumenTextoSkill
