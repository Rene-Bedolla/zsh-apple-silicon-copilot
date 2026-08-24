#!/usr/bin/env python3
"""
Skill: icloud_tagger
Audita y, bajo solicitud explícita, aplica Finder Tags a carpetas raíz de iCloud Drive.
Uso seguro:
  printf 'audit\n' | python3 -m hermes.skills.run_skill icloud_tagger
  printf 'apply\n' | python3 -m hermes.skills.run_skill icloud_tagger
"""
from __future__ import annotations

import json
import subprocess
from datetime import datetime
from pathlib import Path

from .base import Skill

CONFIG_PATH = Path(__file__).parent / "config" / "icloud_tags_map.json"
LOG_PATH = Path.home() / "Documents/dotfiles/hermes/progress" / "icloud_tagger.log"
TAG_TIMEOUT_SECONDS = 10


def _run(cmd: list[str]) -> str:
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=TAG_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(
            f"timeout después de {TAG_TIMEOUT_SECONDS}s: {' '.join(cmd)}"
        ) from exc

    if result.returncode != 0:
        raise RuntimeError(
            f"comando falló: {' '.join(cmd)} -> {result.stderr.strip()}"
        )
    return result.stdout.strip()


def _tags_existentes(ruta: Path) -> set[str]:
    salida = _run(["tag", "-N", "-l", str(ruta)])
    return {item.strip() for item in salida.split(",") if item.strip()} if salida else set()


class ICloudTaggerSkill(Skill):
    name = "icloud_tagger"
    description = "Audita o aplica Finder Tags a carpetas raíz de iCloud Drive usando un mapeo JSON."

    async def run(self, input_text: str = "", **kwargs) -> str:
        modo = input_text.strip().lower() or "audit"

        if modo not in {"audit", "apply"}:
            return "❌ Modo no válido. Usa exactamente: audit o apply."

        if not CONFIG_PATH.exists():
            return f"❌ No existe config: {CONFIG_PATH}"

        try:
            cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            return f"❌ JSON inválido en {CONFIG_PATH}: {exc}"

        root = Path(cfg["icloud_root"]).expanduser()
        if not root.is_dir():
            return f"❌ Ruta iCloud no encontrada: {root}"

        correctas: list[str] = []
        sin_tag: list[str] = []
        distintas: list[str] = []
        aplicadas: list[str] = []
        errores: list[str] = []

        for grupo in cfg["mapeo"]:
            etiqueta_esperada = grupo["tag"]

            for nombre_carpeta in grupo["carpetas"]:
                ruta = root / nombre_carpeta
                print(f"→ Revisando: {nombre_carpeta}", flush=True)

                if not ruta.is_dir():
                    errores.append(f"{nombre_carpeta}: carpeta no encontrada")
                    continue

                try:
                    existentes = _tags_existentes(ruta)
                except RuntimeError as exc:
                    errores.append(f"{nombre_carpeta}: {exc}")
                    continue

                if etiqueta_esperada in existentes:
                    correctas.append(nombre_carpeta)
                    continue

                actual = ", ".join(sorted(existentes)) if existentes else "sin etiqueta"
                if modo == "apply":
                    try:
                        _run(["tag", "-a", etiqueta_esperada, str(ruta)])
                        aplicadas.append(f"{nombre_carpeta} → {etiqueta_esperada}")
                    except RuntimeError as exc:
                        errores.append(f"{nombre_carpeta}: {exc}")
                elif existentes:
                    distintas.append(
                        f"{nombre_carpeta}: tiene [{actual}], esperaba [{etiqueta_esperada}]"
                    )
                else:
                    sin_tag.append(
                        f"{nombre_carpeta}: espera [{etiqueta_esperada}]"
                    )

        resumen = [
            f"Modo: {modo}",
            f"✅ Correctas: {len(correctas)}",
            f"⏳ Sin etiqueta: {len(sin_tag)}",
            f"🔶 Etiqueta distinta: {len(distintas)}",
            f"✳️ Aplicadas: {len(aplicadas)}",
            f"⚠️ Errores/timeout: {len(errores)}",
        ]

        if sin_tag:
            resumen.extend(["", "SIN ETIQUETA:", *sin_tag])
        if distintas:
            resumen.extend(["", "ETIQUETA DISTINTA:", *distintas])
        if aplicadas:
            resumen.extend(["", "APLICADAS:", *aplicadas])
        if errores:
            resumen.extend(["", "ERRORES/TIMEOUT:", *errores])

        resultado = "\n".join(resumen)
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with LOG_PATH.open("a", encoding="utf-8") as log:
            log.write(f"[{datetime.now().isoformat(timespec='seconds')}]\n")
            log.write(resultado)
            log.write("\n\n")

        return resultado


SkillClass = ICloudTaggerSkill
