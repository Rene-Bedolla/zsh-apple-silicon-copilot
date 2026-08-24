#!/usr/bin/env python3
from __future__ import annotations

from abc import ABC, abstractmethod
from importlib import import_module
from pathlib import Path
from typing import Dict, Type
import sys


class Skill(ABC):
    name: str = ""
    description: str = ""

    def __init__(self) -> None:
        if not getattr(self, "name", None):
            raise ValueError(f"{self.__class__.__name__} debe definir 'name'.")
        if not getattr(self, "description", None):
            raise ValueError(f"{self.__class__.__name__} debe definir 'description'.")

    @abstractmethod
    async def run(self, input_text: str, **kwargs) -> str:
        raise NotImplementedError


def _resolve_skill_class(module, module_name: str) -> Type[Skill] | None:
    explicit = getattr(module, "SkillClass", None)
    if explicit is not None:
        if not isinstance(explicit, type) or not issubclass(explicit, Skill) or explicit is Skill:
            print(f"[Skills] Error: {module_name}.SkillClass no es una subclase válida de Skill.", file=sys.stderr)
            return None
        return explicit

    candidates: list[Type[Skill]] = []
    for attr_name in dir(module):
        attr = getattr(module, attr_name)
        if not (isinstance(attr, type) and issubclass(attr, Skill) and attr is not Skill):
            continue
        if getattr(attr, "__module__", None) != module_name:
            continue
        candidates.append(attr)

    if len(candidates) == 1:
        return candidates[0]
    if len(candidates) == 0:
        print(f"[Skills] Error: {module_name} no expone SkillClass ni contiene una clase Skill válida.", file=sys.stderr)
        return None

    print(f"[Skills] Error: {module_name} contiene múltiples clases Skill. Exporta explícitamente `SkillClass = TuClase`.", file=sys.stderr)
    return None


def load_skills() -> Dict[str, Skill]:
    skills_dir = Path(__file__).parent
    skills: Dict[str, Skill] = {}

    for path in sorted(skills_dir.glob("skill_*.py")):
        if path.name in {"__init__.py", "base.py"}:
            continue

        module_name = f"hermes.skills.{path.stem}"
        try:
            module = import_module(module_name)
        except Exception as e:
            print(f"[Skills] Error importando {module_name}: {e}", file=sys.stderr)
            continue

        skill_cls = _resolve_skill_class(module, module_name)
        if skill_cls is None:
            continue

        try:
            instance = skill_cls()
        except Exception as e:
            print(f"[Skills] Error instanciando {skill_cls.__name__} en {module_name}: {e}", file=sys.stderr)
            continue

        if instance.name in skills:
            print(f"[Skills] Advertencia: skill duplicado real '{instance.name}' entre módulos. Se conserva el primero y se ignora {module_name}.", file=sys.stderr)
            continue

        skills[instance.name] = instance

    return skills
