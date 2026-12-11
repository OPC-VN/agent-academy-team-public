"""Build a local release candidate from an isolated one-commit Git snapshot."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import stat
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import unicodedata
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile

ROOT = Path(__file__).resolve().parents[1]
MAX_MEMBER = 16 * 1024 * 1024
MAX_PACKAGE = 64 * 1024 * 1024
PRIVATE_DIRS = {".git", ".tmp", "runtime", "workspaces", "target", "__pycache__", ".venv",
                "_private", "_transfer", "_confidential", "spikes", "submissions"}
PRIVATE_ROOTS = {"docs/plans", "docs/evidence"}
SOURCE_BYTES = re.compile(
    r"\b(?:S[P]R|R[Q])-\d+\b|"
    r"(?:ghp_|github_pat_|sk-ant-)[A-Za-z0-9_-]{24,}|"
    r"-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----"
)
BINARY_SUFFIXES = {".doc", ".docx", ".ppt", ".pptx", ".xlsx", ".pdf", ".png", ".jpg", ".jpeg", ".webp"}
VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z]+(?:[.-][0-9A-Za-z]+)*)?")


def normalized(text: str) -> str:
    return unicodedata.normalize("NFKC", text).casefold()


def check_text(name: str, text: str, terms: tuple[str, ...], *, source: bool = False) -> None:
    if source and SOURCE_BYTES.search(text):
        raise ValueError(f"{name}: internal marker or credential-like text")
    folded = normalized(text)
    if any(re.search(r"(?<!\w)" + re.escape(normalized(term)) + r"(?!\w)", folded) for term in terms):
        raise ValueError(f"{name}: restricted release term")


def archive_members(data: bytes) -> dict[str, bytes]:
    if len(data) > MAX_PACKAGE:
        raise ValueError("archive exceeds its compressed size limit")
    with ZipFile(io.BytesIO(data)) as archive:
        files = {}
        total = 0
        for info in archive.infolist():
            if info.is_dir():
                continue
            path = PurePosixPath(info.filename)
            key = normalized(info.filename)
            total += info.file_size
            if (path.is_absolute() or ".." in path.parts or "\\" in info.filename or ":" in info.filename
                    or stat.S_ISLNK(info.external_attr >> 16)):
                raise ValueError("archive contains an unsafe path or link")
            if key in files or info.file_size > MAX_MEMBER or total > MAX_PACKAGE:
                raise ValueError("archive contains a duplicate path or exceeds size limits")
            files[key] = (info.filename, archive.read(info))
        return dict(files.values())


def checked_source(data: bytes, terms: tuple[str, ...]) -> dict[str, bytes]:
    files = archive_members(data)
    for name, content in files.items():
        path = PurePosixPath(name)
        if (set(normalized(p) for p in path.parts) & PRIVATE_DIRS
                or any(name.startswith(root + "/") for root in PRIVATE_ROOTS)
                or path.name in {"UPSTREAM.md", "upstream.json", ".agile.json"}
                or path.suffix.casefold() in BINARY_SUFFIXES):
            raise ValueError(f"{name}: private location or binary in source archive")
        check_text(name, name, terms)
        text = content.decode("utf-8-sig")
        if "\0" in text:
            raise ValueError(f"{name}: unexpected non-text source")
        check_text(name, text, terms, source=True)
    return files


def checked_asset(name: str, data: bytes, terms: tuple[str, ...]) -> None:
    check_text(name, name, terms)
    suffix = Path(name).suffix.casefold()
    if suffix == ".png":
        if data[:8] != b"\x89PNG\r\n\x1a\n":
            raise ValueError(f"{name}: invalid PNG")
        offset = 8
        while offset + 12 <= len(data):
            length, kind = struct.unpack_from(">I4s", data, offset)
            if kind in (b"tEXt", b"zTXt", b"iTXt", b"eXIf"):
                raise ValueError(f"{name}: PNG contains textual or EXIF metadata")
            offset += length + 12
            if kind == b"IEND" and length == 0 and offset == len(data):
                return
        raise ValueError(f"{name}: truncated or invalid PNG chunk sequence")
    if suffix not in {".docx", ".pptx", ".xlsx"}:
        raise ValueError(f"{name}: unsupported release asset format")
    parts = archive_members(data)
    if "[Content_Types].xml" not in parts:
        raise ValueError(f"{name}: missing Office content types")
    for part, payload in parts.items():
        label = f"{name}/{part}"
        check_text(label, part, terms, source=True)
        if any(section in part.casefold() for section in ("embeddings/", "activex", "vbaproject", "customxml/")):
            raise ValueError(f"{label}: embedded, active or custom XML content requires removal")
        if part.casefold().endswith((".xml", ".rels")):
            import_text = payload.decode("utf-8-sig")
            if re.search(r"<!\s*(?:DOCTYPE|ENTITY)", import_text, re.I):
                raise ValueError(f"{label}: unexpected XML declaration")
            root = ElementTree.fromstring(import_text)
            if any(node.get("TargetMode", "").casefold() == "external" for node in root.iter()):
                raise ValueError(f"{label}: Office file contains an external relationship")
            check_text(label, import_text, terms, source=True)
            check_text(label, "".join(root.itertext()), terms, source=True)
            check_text(label, " ".join(root.itertext()), terms, source=True)
        elif "/media/" in part.casefold():
            checked_asset(label, payload, terms)
        else:
            raise ValueError(f"{label}: remove unclassified binary parts, including preview thumbnails")


def lookup_digest(path: str, data: bytes) -> dict[str, str | int]:
    return {"path": path, "length": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def verify_inventory(content: dict[str, bytes], entries: object) -> list[dict]:
    if not isinstance(entries, list):
        raise ValueError("inventory must list each approved member")
    reviewed = {}
    for entry in entries:
        if not isinstance(entry, dict) or not all(
            isinstance(entry.get(key), str) and entry[key] for key in ("path", "sha256", "kind", "license")
        ):
            raise ValueError("inventory entry requires path, SHA-256, kind and license")
        name = entry["path"]
        if name in reviewed or re.fullmatch(r"[0-9a-f]{64}", entry["sha256"]) is None:
            raise ValueError("inventory has a duplicate member or invalid SHA-256")
        reviewed[name] = entry
    if content.keys() != reviewed.keys():
        raise ValueError("inventory and candidate contain different paths")
    results = []
    for name, blob in sorted(content.items()):
        digest = lookup_digest(name, blob)
        if digest["sha256"] != reviewed[name]["sha256"]:
            raise ValueError(f"{name}: bytes differ from the reviewed inventory")
        results.append(digest | {"kind": reviewed[name]["kind"], "license": reviewed[name]["license"],
                                 "scan_status": "passed"})
    return results


def load_terms(profiles: list[Path]) -> tuple[str, ...]:
    terms = set()
    resolved = set()
    for path in profiles:
        identity = path.resolve()
        current = {line.strip() for line in identity.read_text(encoding="utf-8-sig").splitlines()
                   if line.strip() and not line.lstrip().startswith("#")}
        if identity in resolved or not current:
            raise ValueError("name, customer and internal project profiles must be distinct nonempty files")
        resolved.add(identity)
        terms.update(current)
    return tuple(sorted(terms))


def git(*args: str) -> bytes:
    return subprocess.run(
        ["git", "-C", str(ROOT), *args], check=True, capture_output=True, timeout=60,
    ).stdout


def build(commit: str, version: str, output: Path, assets: list[Path], terms: tuple[str, ...],
          inventory: dict) -> None:
    if re.fullmatch(r"[0-9a-f]{40}", commit) is None or git("show", "-s", "--format=%P", commit).strip():
        raise ValueError("use the full SHA of a single-commit release snapshot")
    if not VERSION.fullmatch(version):
        raise ValueError("invalid release version")
    if output.exists():
        raise ValueError("choose a new output directory")
    if output.resolve().is_relative_to(ROOT):
        raise ValueError("release output must be outside the source checkout")
    if inventory.get("commit") != commit or inventory.get("version") != version:
        raise ValueError("inventory must be approved for this commit and version")
    support = inventory.get("support")
    if not isinstance(support, dict) or not support:
        raise ValueError("inventory must record the supported scope")
    source = git("archive", "--format=zip", commit)
    files = checked_source(source, terms)
    source_members = verify_inventory(files, inventory["source_members"])
    for path in (".claude-plugin/plugin.json", ".codex-plugin/plugin.json", ".claude-plugin/marketplace.json"):
        manifest = json.loads(files[path])
        stamped = manifest.get("version") if "plugins" not in manifest else manifest["plugins"][0].get("version")
        if stamped != version:
            raise ValueError(f"{path}: manifest version differs from requested candidate")
    archive_name = f"agent-academy-team-{version}.zip"
    asset_data = {}
    for path in assets:
        data = path.read_bytes()
        if len(data) > MAX_MEMBER or path.name.casefold() in {name.casefold() for name in (*asset_data, archive_name)}:
            raise ValueError("duplicate or oversized asset")
        checked_asset(path.name, data, terms)
        asset_data[path.name] = data
    asset_members = verify_inventory(asset_data, inventory["assets"])
    source_record = lookup_digest(archive_name, source) | {
        "kind": "source-archive", "license": "See LICENSE and NOTICE", "scan_status": "passed",
    }
    payload = {archive_name: source, **asset_data}
    manifest = {
        "version": version,
        "commit": commit,
        "support": support,
        "source_members": source_members,
        "files": [source_record, *asset_members],
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temporary:
        staged = Path(temporary) / "candidate"
        staged.mkdir()
        for name, blob in payload.items():
            (staged / name).write_bytes(blob)
        (staged / "release-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        if output.exists():
            raise ValueError("release directory appeared during build")
        staged.rename(output)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", required=True, help="full SHA of a one-commit snapshot")
    parser.add_argument("--version", required=True)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--asset", action="append", type=Path, default=[])
    parser.add_argument("--inventory", required=True, type=Path, help="reviewed release inventory JSON")
    for profile in ("owner", "customer", "source"):
        parser.add_argument(f"--{profile}-terms", required=True, type=Path,
                            help="private restricted-name list, one term per line")
    args = parser.parse_args()
    try:
        terms = load_terms([args.owner_terms, args.customer_terms, args.source_terms])
        inventory = json.loads(args.inventory.read_text(encoding="utf-8-sig"))
        if not isinstance(inventory, dict):
            raise ValueError("inventory must be a JSON object")
        build(args.commit, args.version, args.out, args.asset, terms, inventory)
    except (OSError, ValueError, KeyError, IndexError, BadZipFile, ElementTree.ParseError,
            subprocess.SubprocessError) as exc:
        print(f"candidate: {exc}", file=sys.stderr)
        return 2
    print(args.out / "release-manifest.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
