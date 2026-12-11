"""Resolve compatibility entry points to the course tools shipped in the skill."""

from importlib import import_module
from pathlib import Path
import sys
from types import ModuleType


def load_tool(name: str) -> ModuleType:
    package_name = "_agent_academy_course"
    if package_name not in sys.modules:
        skill_scripts = Path(__file__).resolve().parents[1] / "skills" / "course-design" / "scripts"
        package = ModuleType(package_name)
        package.__path__ = [str(skill_scripts)]
        sys.modules[package_name] = package
    return import_module(f"{package_name}.{name}")
