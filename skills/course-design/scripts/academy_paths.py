"""Resolve Academy output locations without creating or moving workspace data."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path, PureWindowsPath
import re
import sys

DEFAULTS = {
    "academy": "01_ACADEMY",
    "curriculum": "02_CURRICULUM",
    "materials": "03_COURSE_MATERIALS",
    "assessments": "04_ASSESSMENTS",
    "classroom": "05_TRAINING_DELIVERY/classroom",
    "grading": "06_LEARNER_EVALUATION/grading",
    "learners": "06_LEARNER_EVALUATION/learners",
}
ALIASES = {
    "academy": ("Academy", "01_TRAINING_STRATEGY"),
    "curriculum": ("Curriculum",),
    "materials": ("Materials", "Course_Materials"),
    "assessments": ("Assessments",),
    "classroom": ("Classroom",),
    "grading": ("Grading",),
    "learners": ("Learners",),
}
PROTECTED = {".git", ".secret", "_private", "_confidential", "_transfer"}
MARKER = "<!-- academy-workspace -->"
MAPPING = re.compile(r"^<!-- academy-workspace -->[ \t]*\n[ \t]*\x60{3}json[ \t]*\n(.*?)^\x60{3}[ \t]*$", re.M | re.S)
READ_LIMIT = 65_536


def safe_path(path: Path) -> Path:
    """Refuse private zones and directory redirects along the chosen path."""
    path = path.expanduser().absolute()
    if any(part.casefold() in PROTECTED or part == ".." for part in path.parts):
        raise ValueError("path enters a protected location or uses a parent component")
    for part in (path, *path.parents):
        if part.is_symlink() or getattr(part, "is_junction", lambda: False)():
            raise ValueError("workspace paths cannot traverse a symlink or junction")
    return path.resolve()


def child_path(root: Path, value: object) -> Path:
    if not isinstance(value, str) or not value.strip() or "\\" in value:
        raise ValueError("workspace paths must be nonempty relative paths using '/'")
    windows = PureWindowsPath(value)
    if windows.anchor or ":" in value or any(ord(ch) < 32 for ch in value):
        raise ValueError("workspace paths must be relative")
    path = safe_path(root / value)
    if path == root or not path.is_relative_to(root):
        raise ValueError("workspace path must remain under its root")
    return path


def unique_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    record = dict(pairs)
    if len(record) != len(pairs):
        raise ValueError("workspace README has duplicate keys")
    return record


def read_mapping(root: Path) -> dict[str, Path]:
    readme = safe_path(root / "README.md")
    if not readme.exists():
        return {}
    if not readme.is_file():
        raise ValueError("workspace README must be a regular file in the workspace")
    with readme.open("rb") as handle:
        raw = handle.read(READ_LIMIT + 1)
    if len(raw) > READ_LIMIT:
        raise ValueError("workspace README exceeds 64 KiB")
    text = raw.decode("utf-8-sig").replace("\r\n", "\n")
    if MARKER not in text:
        return {}
    matches = MAPPING.findall(text)
    if len(matches) != 1 or text.count(MARKER) != 1:
        raise ValueError("workspace README must contain one marked JSON mapping")
    document = json.loads(matches[0], object_pairs_hook=unique_keys)
    if (not isinstance(document, dict) or type(document.get("schema_version")) is not int
            or document["schema_version"] != 1 or not isinstance(document.get("paths"), dict)):
        raise ValueError("workspace README requires schema_version 1 and a paths object")
    paths = document["paths"]
    if set(paths) - DEFAULTS.keys():
        raise ValueError("workspace README contains unknown roles")
    return {role: child_path(root, value) for role, value in paths.items()}


def resolve_role(root: Path, role: str, *, managed: bool) -> Path:
    root = safe_path(root)
    if root.exists() and not root.is_dir():
        raise ValueError("workspace root is not a directory")
    mapping = read_mapping(root)
    if role in mapping:
        return mapping[role]
    default = child_path(root, DEFAULTS[role])
    alternatives = [child_path(root, spelling) for spelling in ALIASES[role]]
    candidates = [candidate for candidate in (default, *alternatives) if candidate.is_dir()]
    if len(candidates) > 1:
        raise ValueError(f"ambiguous workspace role '{role}'; define it in README.md")
    if candidates:
        return candidates[0]
    if managed or not root.exists() or not any(entry.is_dir() for entry in root.iterdir()):
        return child_path(root, "01_TRAINING_STRATEGY") if managed and role == "academy" else default
    raise ValueError(f"workspace role '{role}' is missing; define it in README.md")


def managed_root(environ: dict[str, str]) -> Path | None:
    if base := environ.get("OPCOS_ROOT"):
        root = safe_path(Path(base))
        config = safe_path(root / "paths.json")
        if not config.is_file():
            raise ValueError("OPCOS_ROOT has no paths.json")
        layout = json.loads(config.read_text(encoding="utf-8-sig"))
        areas = layout.get("areas", []) if isinstance(layout, dict) else []
        matches = [item for item in areas if isinstance(item, dict) and item.get("id") == "academy_workspace"]
        if len(matches) != 1:
            raise ValueError("OPCOS_ROOT has no unique academy_workspace area")
        return child_path(root, matches[0].get("rel_path"))
    if base := environ.get("OPCOS_WORKSPACES"):
        return child_path(safe_path(Path(base)), "10_ACADEMY")
    return None


def find_path(
    role: str, *, repo: Path, environ: dict[str, str], explicit: Path | None, allow_learners: bool,
) -> Path:
    if role == "learners" and not (allow_learners or environ.get("ACADEMY_SAVE_LEARNERS") == "1"):
        raise ValueError("learner storage must be enabled explicitly with --allow-learner-storage")
    if explicit is not None:
        return resolve_role(explicit, role, managed=False)
    if selected := environ.get("WS_AGENT_ACADEMY_TEAM"):
        return resolve_role(Path(selected), role, managed=False)
    if selected := environ.get("ACADEMY_WORK"):
        root = safe_path(Path(selected))
        return child_path(root, role) if role in ("classroom", "learners") else root
    if root := managed_root(environ):
        return resolve_role(root, role, managed=True)
    if (repo / ".git").exists():
        group = role if role in ("classroom", "learners", "grading") else "out"
        return child_path(safe_path(repo), f"workspaces/{group}")
    raise ValueError("set WS_AGENT_ACADEMY_TEAM or select --workspace outside the plugin cache")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=DEFAULTS)
    parser.add_argument("--workspace", type=Path, help="root containing the workspace README")
    parser.add_argument("--allow-learner-storage", action="store_true")
    args = parser.parse_args()
    try:
        path = find_path(
            args.role, repo=Path(__file__).resolve().parents[3], environ=dict(os.environ),
            explicit=args.workspace, allow_learners=args.allow_learner_storage,
        )
        if path.exists() and not path.is_dir():
            raise ValueError("resolved output is not a directory")
    except (ValueError, OSError, RuntimeError) as exc:
        print(f"academy workspace: {exc}", file=sys.stderr)
        return 2
    print(path)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="backslashreplace")
    sys.stderr.reconfigure(errors="backslashreplace")
    sys.exit(main())
