#!/usr/bin/env python3
"""Validate, import, and publish an Academy course from LESSON-PLAN.md."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import textwrap
from zipfile import BadZipFile, ZipFile
from xml.etree import ElementTree

if __package__:
    from .academy_paths import find_path, safe_path
else:
    from academy_paths import find_path, safe_path


CANONICAL = "LESSON-PLAN.md"
LEGACY = "LESSON_PLAN.md"
REQUIRED_SECTIONS = ("Khung khóa", "Mục tiêu", "Bản đồ buổi", "Kịch bản từng buổi", "Học liệu dẫn xuất")
TITLES = {
    "syllabus": "Đề cương",
    "lesson-plan": "Giáo án",
    "lab-guide": "Phiếu thực hành",
    "reading": "Tài liệu đọc",
}
GUIDE_FIELDS = {
    "context": "Bối cảnh",
    "preparation": "Chuẩn bị",
    "steps": "Các bước",
    "deliverable": "Đầu ra",
    "self_check": "Tự kiểm",
    "references": "Tham chiếu",
}
PRIVATE_FIELDS = ("Ghi chú giảng viên", "Đáp án")
ARTIFACTS = (*TITLES, "slides")
SAFE_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,47}\Z")
WORD_NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}


@dataclass(frozen=True)
class Objective:
    id: str
    description: str
    evidence: str


@dataclass(frozen=True)
class Activity:
    minutes: int
    name: str
    objectives: tuple[str, ...]
    check: str


@dataclass(frozen=True)
class Session:
    id: str
    name: str
    minutes: int
    objectives: tuple[str, ...]
    activities: tuple[Activity, ...]
    private: tuple[str, ...]


@dataclass(frozen=True)
class Plan:
    course_id: str
    revision: str
    status: str
    title: str
    audience: str
    minutes: int
    objectives: tuple[Objective, ...]
    sessions: tuple[Session, ...]
    guides: dict[str, dict[str, str]]


def find_source(path: Path) -> Path:
    """An explicit file selects it. Directory lookup detects conflicting alternatives."""
    if path.is_file():
        return path
    if not path.is_dir():
        raise ValueError(f"Không tìm thấy nguồn {path}")
    modern, alternate = (path / name for name in (CANONICAL, LEGACY))
    if modern.is_file():
        if alternate.is_file() and source_text(modern) != source_text(alternate):
            raise ValueError(f"Hai giáo án khác nhau. Chọn tệp nguồn: {modern} và {alternate}")
        return modern
    if alternate.is_file():
        return alternate
    candidates = sorted({p for p in path.glob("*_SYLLABUS.md") if p.is_file()})
    if (path / "SYLLABUS.md").is_file():
        candidates.insert(0, path / "SYLLABUS.md")
    if len(candidates) == 1:
        return candidates[0]
    names = ", ".join(p.name for p in candidates)
    if names:
        raise ValueError(f"Tìm thấy nhiều syllabus. Chọn tệp nguồn: {names}")
    raise ValueError(f"Thiếu {CANONICAL} trong {path}")


def source_text(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def sections(content: str, level: int) -> dict[str, str]:
    chunks = re.split(rf"^{'#' * level} +([^#\n].*?) *$", content, flags=re.MULTILINE)
    found = {}
    for name, body in zip(chunks[1::2], chunks[2::2]):
        if name in found:
            raise ValueError(f"Trùng mục {name}")
        found[name] = body
    return found


def fields(content: str, label: str, required: tuple[str, ...]) -> dict[str, str]:
    result = {}
    for line in content.splitlines():
        key, _, value = line.strip().removeprefix("- ").partition(":")
        if key in required:
            if key in result:
                raise ValueError(f"{label}: trùng trường {key}")
            result[key] = value.strip()
    for key in required:
        if not result.get(key):
            raise ValueError(f"{label}: thiếu trường {key}")
    return result


def table(content: str, label: str, header: tuple[str, ...]) -> list[tuple[str, ...]]:
    rows = [tuple(part.strip() for part in line.strip()[1:-1].split("|"))
            for line in content.splitlines()
            if line.lstrip().startswith("|") and line.rstrip().endswith("|")]
    if len(rows) < 3 or rows[0] != header:
        raise ValueError(f"{label}: cần bảng có cột {' | '.join(header)} và ít nhất một dòng")
    if len(rows[1]) != len(header) or any(not re.fullmatch(r":?-{3,}:?", cell) for cell in rows[1]):
        raise ValueError(f"{label}: sai dòng phân cách cột")
    for number, row in enumerate(rows[2:], 1):
        if len(row) != len(header) or not all(row):
            raise ValueError(f"{label}: dòng dữ liệu {number} có cột thiếu hoặc thừa")
    return rows[2:]


def positive_minutes(value: str, label: str) -> int:
    if not re.fullmatch(r"[1-9][0-9]{0,6}", value):
        raise ValueError(f"{label}: số phút phải là số nguyên dương")
    return int(value)


def add_id(seen: set[str], value: str, prefix: str) -> None:
    if not re.fullmatch(rf"{prefix}(?!00)[0-9]{{2}}", value) or value in seen:
        raise ValueError(f"Mã {prefix} không hợp lệ hoặc trùng: {value}")
    seen.add(value)


def objective_refs(value: str, allowed: set[str], label: str) -> tuple[str, ...]:
    ids = tuple(re.split(r"[,\s]+", value.strip()))
    for identifier in ids:
        if identifier not in allowed:
            raise ValueError(f"{label}: tham chiếu mục tiêu không hợp lệ {identifier}")
    if len(ids) != len(set(ids)):
        raise ValueError(f"{label}: mục tiêu bị lặp trong {value}")
    return ids


def session_scripts(content: str) -> dict[str, str]:
    scripts = {}
    for title, body in sections(content, 3).items():
        match = re.match(r"(S[0-9]{2})(?=\s|$)", title)
        if not match:
            raise ValueError(f"Kịch bản từng buổi: thiếu mã buổi ở mục {title}")
        session_id = match[1]
        if session_id in scripts:
            raise ValueError(f"Kịch bản từng buổi: trùng mã {session_id}")
        scripts[session_id] = body
    return scripts


def load_plan(path: Path) -> Plan:
    source = find_source(path)
    content = source_text(source)
    frontmatter = re.match(r"\A---\n(.*?)\n---\n(.*)\Z", content, re.DOTALL)
    if not frontmatter:
        raise ValueError(f"{source.name}: thiếu metadata hoặc cần nhập dữ liệu cũ trước")
    meta = fields(frontmatter[1], "Metadata", ("schema_version", "course_id", "revision", "status"))
    if meta["schema_version"] != "1":
        raise ValueError("Metadata: schema_version phải là 1")
    if not all(SAFE_TOKEN.fullmatch(meta[key]) for key in ("course_id", "revision")):
        raise ValueError("Metadata: course_id và revision chỉ dùng chữ không dấu, số, '.', '_' và '-'")
    if meta["status"] not in ("draft", "approved"):
        raise ValueError("Metadata: status phải là draft hoặc approved")
    if meta["status"] == "approved" and re.search(r"^import_review:\s*pending\s*$", frontmatter[1], re.MULTILINE):
        raise ValueError("Bản nhập còn import_review: pending. Rà nguồn cũ và hoàn thiện giáo án trước khi duyệt.")

    body = sections(frontmatter[2], 2)
    for name in REQUIRED_SECTIONS:
        if not body.get(name, "").strip():
            raise ValueError(f"Thiếu mục hoặc mục trống: {name}")

    frame = fields(body["Khung khóa"], "Khung khóa", ("Tên khóa", "Đối tượng", "Tổng phút"))
    minutes = positive_minutes(frame["Tổng phút"], "Khung khóa")
    objectives = tuple(Objective(*row) for row in table(body["Mục tiêu"], "Mục tiêu",
                                                       ("Mã", "Mục tiêu", "Minh chứng")))
    objective_ids: set[str] = set()
    for objective in objectives:
        add_id(objective_ids, objective.id, "LO")

    scripts = session_scripts(body["Kịch bản từng buổi"])
    sessions = []
    session_ids: set[str] = set()
    all_covered: set[str] = set()
    for session_id, name, length, refs in table(body["Bản đồ buổi"], "Bản đồ buổi",
                                               ("Mã", "Tên buổi", "Phút", "Mục tiêu")):
        add_id(session_ids, session_id, "S")
        duration = positive_minutes(length, session_id)
        assigned = objective_refs(refs, objective_ids, session_id)
        if session_id not in scripts:
            raise ValueError(f"{session_id}: thiếu kịch bản")
        script = scripts[session_id]
        activities = tuple(
            Activity(positive_minutes(time, session_id), title, objective_refs(goals, set(assigned), session_id), check)
            for time, title, goals, check in table(script, session_id, ("Phút", "Hoạt động", "Mục tiêu", "Kiểm hiểu"))
        )
        if sum(activity.minutes for activity in activities) != duration:
            raise ValueError(f"{session_id}: tổng phút hoạt động phải bằng {duration}")
        covered = {goal for activity in activities for goal in activity.objectives}
        if missing := set(assigned) - covered:
            raise ValueError(f"{session_id}: thiếu hoạt động cho {', '.join(sorted(missing))}")
        all_covered.update(covered)
        private = tuple(line.strip().removeprefix("- ") for line in script.splitlines()
                        if line.strip().removeprefix("- ").startswith(tuple(f"{key}:" for key in PRIVATE_FIELDS)))
        sessions.append(Session(session_id, name, duration, assigned, activities, private))

    if unknown := scripts.keys() - session_ids:
        raise ValueError(f"Kịch bản có mã chưa khai báo: {', '.join(sorted(unknown))}")
    if unused := objective_ids - all_covered:
        raise ValueError(f"Mục tiêu thiếu hoạt động: {', '.join(sorted(unused))}")
    if sum(session.minutes for session in sessions) != minutes:
        raise ValueError(f"Khung khóa: tổng phút các buổi phải bằng {minutes}")

    guides = {}
    for heading, value in sections(body["Học liệu dẫn xuất"], 3).items():
        for kind in ("lab-guide", "reading"):
            if heading.removesuffix(" .docx") == TITLES[kind]:
                guide = fields(value, heading, tuple(GUIDE_FIELDS.values()))
                guides[kind] = {key: guide[label] for key, label in GUIDE_FIELDS.items()}

    return Plan(meta["course_id"], meta["revision"], meta["status"], frame["Tên khóa"], frame["Đối tượng"],
                minutes, objectives, tuple(sessions), guides)


def publish_new(staged: Path, destination: Path) -> None:
    """Publish atomically with exclusive creation, even if another export writes concurrently."""
    try:
        os.link(staged, destination)
    except OSError as exc:
        if isinstance(exc, FileExistsError):
            raise FileExistsError(f"Tệp đích đã tồn tại: {destination}") from exc
        raise OSError(f"Không ghi được {destination}: {exc}") from exc


def import_legacy(path: Path, destination: Path) -> Path:
    destination = safe_path(destination)
    source = find_source(path)
    if source.name == CANONICAL:
        raise ValueError(f"{CANONICAL} đã là tên nguồn chuẩn")
    if source.name not in (LEGACY, "SYLLABUS.md") and not source.name.endswith("_SYLLABUS.md"):
        raise ValueError(f"Tên nguồn cũ không được hỗ trợ: {source.name}")
    content = source_text(source)
    asset = Path(__file__).resolve().parents[1] / "assets" / "LESSON-PLAN.md"
    draft = source_text(asset)
    draft = re.sub(r"^(Tên khóa|Đối tượng|Tổng phút):.*$", r"\1:", draft, flags=re.MULTILINE)
    if re.match(r"\A---\nschema_version: 1\n", content):
        # Preserve an already structured lesson plan, but require approval of the imported draft.
        frontmatter = re.match(r"\A(---\n.*?\n---\n)(.*)\Z", content, re.DOTALL)
        if frontmatter:
            header = re.sub(r"^status:.*$", "status: draft", frontmatter[1], flags=re.MULTILINE)
            if "status: draft" in header:
                draft = header + frontmatter[2]
    draft = draft.replace("status: draft\n", "status: draft\nimport_review: pending\n", 1)
    archive = "\n".join(f"> {line}" for line in content.splitlines())
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".academy-", dir=destination.parent) as tmp:
        staged = Path(tmp) / CANONICAL
        staged.write_text(draft.rstrip() + "\n\n## Phần cần rà khi nhập\n\n"
                          f"Rà tên, đối tượng, mục tiêu, thời lượng và từng hoạt động từ {source.name}. "
                          "Khi đã hoàn thiện, bỏ dòng import_review: pending rồi duyệt giáo án.\n\n"
                          f"{archive}\n", encoding="utf-8")
        publish_new(staged, destination)
    return destination


def document_fields(plan: Plan, kind: str, audience: str) -> dict[str, str]:
    fields = {
        "title": f"{TITLES[kind]} · {plan.title}",
        "metadata": f"{plan.course_id} · r{plan.revision} · {'Học viên' if audience == 'learner' else 'Giảng viên'}",
        "audience": plan.audience,
    }
    if kind in plan.guides:
        fields.update(plan.guides[kind])
        return fields

    fields.update(
        objectives="\n".join(f"{obj.id} · {obj.description}\nMinh chứng: {obj.evidence}" for obj in plan.objectives),
        schedule=f"Tổng thời lượng: {plan.minutes} phút\n" + "\n".join(
            f"{session.id} · {session.name} · {session.minutes} phút · {', '.join(session.objectives)}"
            for session in plan.sessions
        ),
        assessment="\n".join(f"{obj.id} · {obj.evidence}" for obj in plan.objectives),
    )
    if kind == "lesson-plan":
        fields["activities"] = "\n".join(
            f"{session.id} · {session.name}\n" + "\n".join(
                f"{activity.minutes} phút · {activity.name} · {', '.join(activity.objectives)}\n"
                f"Kiểm hiểu: {activity.check}" for activity in session.activities
            )
            for session in plan.sessions
        )
    if audience == "instructor":
        notes = "\n".join(f"{session.id} · {line}" for session in plan.sessions for line in session.private)
        if notes:
            fields["instructor_notes"] = notes
    return fields


WORD_LABELS = {
    "audience": "Đối tượng",
    "objectives": "Mục tiêu và minh chứng",
    "schedule": "Lộ trình",
    "assessment": "Đánh giá",
    "activities": "Các hoạt động và kiểm tra mức độ hiểu bài",
    "instructor_notes": "Nội dung dành cho giảng viên",
    **GUIDE_FIELDS,
}
TEMPLATE_FIELDS = {
    "syllabus": {"title", "metadata", "audience", "objectives", "schedule", "assessment"},
    "lesson-plan": {"title", "metadata", "audience", "objectives", "schedule", "assessment", "activities"},
    "lab-guide": {"title", "metadata", "audience", *GUIDE_FIELDS},
    "reading": {"title", "metadata", "audience", *GUIDE_FIELDS},
}


def office_command(tool: str, *args: str | Path, structured: bool = False) -> dict:
    env = {**os.environ, "OFFICECLI_NO_AUTO_RESIDENT": "1"}
    command = [tool, *(str(arg) for arg in args)]
    if structured:
        command.append("--json")
    result = subprocess.run(command, env=env, capture_output=True, encoding="utf-8", errors="replace",
                            timeout=90, check=False)
    if result.returncode != 0:
        summary = result.stderr or result.stdout
        raise ValueError(f"OfficeCLI {args[0]}: {summary.strip()[:900]}")
    if not structured:
        return {}
    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise ValueError(f"OfficeCLI {args[0]}: thiếu phản hồi JSON") from exc
    if payload.get("success") is not True:
        raise ValueError(f"OfficeCLI {args[0]}: {payload}")
    return payload


def office_batch(tool: str, target: Path, ops: list[dict]) -> None:
    batch = target.with_suffix(".operations.json")
    batch.write_text(json.dumps(ops, ensure_ascii=False), encoding="utf-8")
    payload = office_command(tool, "batch", target, "--input", batch, structured=True)
    summary = payload["data"]["summary"]
    if summary["succeeded"] != len(ops):
        raise ValueError(f"OfficeCLI batch không ghi đủ {len(ops)} mục vào {target.name}: {summary}")


def office_validate(tool: str, target: Path) -> None:
    payload = office_command(tool, "validate", target, structured=True)
    if payload["data"]["count"] != 0:
        raise ValueError(f"OfficeCLI validate: {target.name}: {payload['data']['errors']}")


def add(parent: str, element: str, **props: str) -> dict:
    return {"command": "add", "parent": parent, "type": element, "props": props}


def write_word(tool: str, target: Path, values: dict[str, str]) -> None:
    def paragraph(text: str, style: str = "Normal", size: str = "11", color: str = "172B4D",
                  *, keep_next: bool = False) -> dict:
        return add("/body", "paragraph", text=text, style=style, font="Calibri", color=color, size=size,
                   spaceAfter="4pt" if style == "Normal" else "6pt",
                   keepNext="true" if keep_next else "false", widowControl="true")

    ops = [paragraph(values["title"], "Title", "25", "173B62", keep_next=True),
           paragraph(values["metadata"], color="42566C")]
    for key, value in values.items():
        if key in WORD_LABELS:
            ops.append(paragraph(WORD_LABELS[key], "Heading1", "18", "173B62", keep_next=True))
            lines = value.splitlines()
            for index, line in enumerate(lines):
                paired = index + 1 < len(lines) and lines[index + 1].startswith(("Minh chứng: ", "Kiểm hiểu: "))
                ops.append(paragraph(line, keep_next=paired))
    office_command(tool, "create", target)
    office_batch(tool, target, ops)
    office_validate(tool, target)


def write_slides(tool: str, target: Path, plan: Plan, session: Session, audience: str) -> None:
    objective_names = {objective.id: objective.description for objective in plan.objectives}
    metadata = f"{plan.course_id} · r{plan.revision} · {session.id} · "
    metadata += "Học viên" if audience == "learner" else "Giảng viên"
    objectives = "\n".join(f"{identifier} · {objective_names[identifier]}" for identifier in session.objectives)
    notes = f"{session.minutes} phút. Mục tiêu: {', '.join(session.objectives)}."
    if audience == "instructor":
        notes = "\n".join((notes, *session.private))

    pages = [(session.name, objectives, notes)]
    for number, activity in enumerate(session.activities, 1):
        title = f"Hoạt động {number} · {activity.minutes} phút"
        body = f"{activity.name}\n\nKiểm hiểu: {activity.check}"
        pages.append((title, body, f"Mục tiêu: {', '.join(activity.objectives)}"))

    ops = []
    slide_number = 0
    for title, body, notes in pages:
        # Line and slide breaks keep long approved text editable and visually readable.
        lines = [line for paragraph in body.splitlines() for line in textwrap.wrap(paragraph, 58) or [""]]
        for start in range(0, len(lines), 8):
            slide_number += 1
            ops.append(add("/", "slide", layout="Blank", background="F4F8FC"))
            parent = f"/slide[{slide_number}]"
            display = title if start == 0 else f"{title} (tiếp)"
            title_text = "\n".join(textwrap.wrap(display, 34))
            ops.append(add(parent, "shape", name="Title", text=title_text, size="36", bold="true", font="Calibri",
                           color="173B62", x="1.6cm", y="1.4cm", w="22cm", h="4.5cm", autoFit="shrink"))
            ops.append(add(parent, "shape", name="Content", text="\n".join(lines[start:start + 8]), size="19",
                           font="Calibri", color="172B4D", x="1.6cm", y="6.2cm", w="22cm", h="10cm"))
            ops.append(add(parent, "shape", name="Course metadata", text=metadata, size="11", font="Calibri",
                           color="42566C", x="1.6cm", y="17.0cm", w="22cm", h="0.9cm"))
            ops.append(add(parent, "notes", text=notes))
    office_command(tool, "create", target)
    office_batch(tool, target, ops)
    office_validate(tool, target)


def word_paragraphs(path: Path) -> list[str]:
    with ZipFile(path) as archive:
        root = ElementTree.fromstring(archive.read("word/document.xml"))
    return ["".join(t.text or "" for t in p.findall(".//w:t", WORD_NS))
            for p in root.findall(".//w:p", WORD_NS)]


def read_template_map(path: Path | None) -> dict:
    if path is None:
        return {}
    config = json.loads(source_text(path))
    if not isinstance(config, dict) or config.keys() - TITLES.keys():
        raise ValueError("Bản đồ mẫu phải là đối tượng JSON theo mã tài liệu Word hợp lệ")
    return config


WORD_TAG = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
PUBLIC_LABELS = {*WORD_LABELS.values(), *TITLES.values(), "Học liệu", "Tài liệu học viên"}
UNSUPPORTED_LEARNER_NODES = {
    "ins", "del", "moveFrom", "moveTo", "vanish", "webHidden", "specVanish",
    "fldSimple", "fldChar", "instrText", "sdt", "drawing", "pict", "object",
    "hyperlink", "altChunk", "commentRangeStart", "commentRangeEnd", "commentReference",
    "footnoteReference", "endnoteReference", "vMerge", "gridSpan",
}


def native_learner_template(tool: str, template: Path, target: Path, mapping: dict[str, str],
                            values: dict[str, str]) -> None:
    """Rebuild a limited learner layout in a fresh package from reviewed lesson text."""
    replacements = {marker: values[field] for field, marker in mapping.items()}

    def verify(nodes: ElementTree.Element, part: str) -> None:
        for element in nodes.iter():
            if element.tag.removeprefix(WORD_TAG) in UNSUPPORTED_LEARNER_NODES:
                raise ValueError(f"Mẫu học viên: {part} có nội dung động hoặc ẩn. Dùng mẫu chỉ có ô trống và nhãn chuẩn.")

    def fill(paragraph: ElementTree.Element, fields_allowed: bool) -> str:
        text = "".join(element.text or "" for element in paragraph.findall(".//w:t", WORD_NS)).strip()
        if not text:
            return ""
        if text in PUBLIC_LABELS or text.rstrip(":") in PUBLIC_LABELS:
            return text
        for marker, value in replacements.items():
            if fields_allowed and text.endswith(marker):
                prefix = text.removesuffix(marker).strip()
                if not prefix or prefix.rstrip(":") in PUBLIC_LABELS:
                    return f"{prefix} {value}" if prefix else value
        raise ValueError("Mẫu học viên có chữ ngoài trường ánh xạ hoặc nhãn chuẩn. "
                         "Bỏ chữ cố định trong thân, đầu trang và chân trang rồi thử lại.")

    def paragraph_props(paragraph: ElementTree.Element) -> dict[str, str]:
        props = {}
        style = paragraph.find("w:pPr/w:pStyle", WORD_NS)
        if style is not None:
            name = style.get(f"{WORD_TAG}val", "")
            if re.fullmatch(r"Normal|Title|Subtitle|Heading[1-6]", name):
                props["style"] = name
        alignment = paragraph.find("w:pPr/w:jc", WORD_NS)
        if alignment is not None:
            name = alignment.get(f"{WORD_TAG}val", "")
            if name in ("left", "center", "right", "both"):
                props["align"] = name
        color = paragraph.find("w:r/w:rPr/w:color", WORD_NS)
        if color is not None:
            value = color.get(f"{WORD_TAG}val", "")
            if re.fullmatch(r"[0-9a-fA-F]{6}", value):
                props["color"] = value
        return props

    ops = []
    with ZipFile(template) as archive:
        root = ElementTree.fromstring(archive.read("word/document.xml"))
        verify(root, "thân văn bản")
        body = root.find("w:body", WORD_NS)
        for child in body:
            if child.tag == f"{WORD_TAG}p":
                ops.append(add("/body", "paragraph", text=fill(child, True), **paragraph_props(child)))
            elif child.tag == f"{WORD_TAG}tbl":
                rows = [row.findall("w:tc", WORD_NS) for row in child.findall("w:tr", WORD_NS)]
                if not rows or not rows[0] or any(len(row) != len(rows[0]) for row in rows):
                    raise ValueError("Mẫu học viên cần bảng chữ nhật, không gộp ô.")
                ops.append(add("/body", "table", rows=str(len(rows)), cols=str(len(rows[0])), style="TableGrid"))
                table_number = sum(op["type"] == "table" for op in ops)
                for r, row in enumerate(rows, 1):
                    for c, cell in enumerate(row, 1):
                        paragraphs = cell.findall("w:p", WORD_NS)
                        if len(cell) != len(paragraphs) + (cell.find("w:tcPr", WORD_NS) is not None):
                            raise ValueError("Mẫu học viên chỉ hỗ trợ đoạn văn trong ô bảng.")
                        for paragraph in paragraphs:
                            text = fill(paragraph, True)
                            if text:
                                path = f"/body/tbl[{table_number}]/tr[{r}]/tc[{c}]"
                                ops.append(add(path, "paragraph", text=text, **paragraph_props(paragraph)))
            elif child.tag != f"{WORD_TAG}sectPr":
                raise ValueError("Mẫu học viên chỉ hỗ trợ đoạn văn và bảng trong thân văn bản.")

        for part in ("header", "footer"):
            selected = [name for name in archive.namelist() if re.fullmatch(rf"word/{part}[0-9]+\.xml", name)]
            if len(selected) > 1:
                raise ValueError("Mẫu học viên hỗ trợ tối đa một đầu trang và một chân trang.")
            if selected:
                root = ElementTree.fromstring(archive.read(selected[0]))
                verify(root, part)
                parts = [fill(paragraph, False) for paragraph in root.findall(".//w:p", WORD_NS)]
                if any(parts):
                    ops.append(add("/", part, text=" ".join(filter(None, parts))))

    office_command(tool, "create", target)
    office_batch(tool, target, ops)


def apply_template(tool: str, source: Path, entry: object, kind: str, target: Path,
                   values: dict[str, str], *, audience: str) -> None:
    if not isinstance(entry, dict) or not isinstance(entry.get("template"), str):
        raise ValueError("Thiếu 'template' là đường dẫn .docx")
    mapping = entry.get("fields")
    if not isinstance(mapping, dict):
        raise ValueError("Thiếu đối tượng 'fields'")
    required = TEMPLATE_FIELDS[kind] | (values.keys() & {"instructor_notes"})
    absent = required - mapping.keys()
    if absent:
        raise ValueError(f"Thiếu ánh xạ: {', '.join(sorted(absent))}")
    if extras := mapping.keys() - values.keys():
        raise ValueError(f"Trường không được cấp cho bản này: {', '.join(sorted(extras))}")
    if any(not isinstance(marker, str) or not re.fullmatch(r"\{\{[A-Za-z][A-Za-z0-9_]*\}\}", marker)
           for marker in mapping.values()):
        raise ValueError("Placeholder cần dạng {{FIELD_NAME}}")
    if len(set(mapping.values())) != len(mapping):
        raise ValueError("Mỗi trường phải có placeholder riêng")
    template = source.parent / entry["template"]
    if template.suffix.lower() != ".docx":
        raise ValueError("Chỉ hỗ trợ mẫu .docx")
    paragraphs = word_paragraphs(template)
    for field, marker in mapping.items():
        if sum(p.count(marker) for p in paragraphs) != 1:
            raise ValueError(f"Trường {field}: cần đúng một {marker} trong phần thân mẫu")
    if audience == "learner":
        native_learner_template(tool, template, target, mapping, values)
    else:
        shutil.copyfile(template, target)
        for field, marker in mapping.items():
            result = office_command(tool, "set", target, "/", "--find", marker, "--replace", values[field], structured=True)
            if result.get("matched") != 1:
                raise ValueError(f"Trường {field}: OfficeCLI không điền đúng một {marker}")
    office_validate(tool, target)
    leftovers = sorted(set(re.findall(r"\{\{[A-Za-z][A-Za-z0-9_]*\}\}", "\n".join(word_paragraphs(target)))))
    if leftovers:
        raise ValueError(f"Mẫu còn placeholder: {', '.join(leftovers)}")


def publish(source: Path, out: Path, audience: str, kinds: list[str] | None = None,
            template_map: Path | None = None) -> tuple[list[Path], list[str]]:
    plan = load_plan(source)
    out = safe_path(out)
    if plan.status != "approved":
        raise ValueError(f"{CANONICAL} cần status: approved trước khi xuất")
    if audience not in ("learner", "instructor"):
        raise ValueError("Audience phải là learner hoặc instructor")
    requested = kinds or [kind for kind in ARTIFACTS if kind not in ("lab-guide", "reading") or kind in plan.guides]
    if len(set(requested)) != len(requested) or set(requested) - set(ARTIFACTS):
        raise ValueError("Chọn mỗi loại đầu ra hợp lệ tối đa một lần")
    for kind in requested:
        if kind in ("lab-guide", "reading") and kind not in plan.guides:
            raise ValueError(f"Học liệu dẫn xuất: thiếu mục {TITLES[kind]}")
    tool = shutil.which("officecli")
    if tool is None:
        raise ValueError("Thiếu OfficeCLI trên PATH. Cài OfficeCLI theo GUIDE rồi chạy officecli --version.")
    prefix = f"{plan.course_id}-r{plan.revision}-{audience}"
    jobs = [(kind, None, f"{prefix}-{kind}.docx") for kind in requested if kind in TITLES]
    if "slides" in requested:
        jobs.extend(("slides", session, f"{prefix}-{session.id}.pptx") for session in plan.sessions)
    for _, _, filename in jobs:
        if os.path.lexists(out / filename):
            raise FileExistsError(f"Tệp đích đã tồn tại: {out / filename}")

    out.mkdir(parents=True, exist_ok=True)
    written = []
    failures = []
    with TemporaryDirectory(prefix=".academy-", dir=out) as tmp:
        staging = Path(tmp)
        values_by_kind = {}
        for kind, session, filename in jobs:
            staged = staging / filename
            if session is None:
                values = document_fields(plan, kind, audience)
                write_word(tool, staged, values)
                values_by_kind[kind] = (values, filename)
            else:
                write_slides(tool, staged, plan, session, audience)
        try:
            for _, _, filename in jobs:
                destination = out / filename
                publish_new(staging / filename, destination)
                written.append(destination)
        except OSError:
            for destination in written:
                try:
                    if destination.samefile(staging / destination.name):
                        destination.unlink()
                except FileNotFoundError:
                    pass
            raise

        try:
            templates = read_template_map(template_map)
        except (OSError, ValueError) as exc:
            return written, [f"Bản đồ mẫu: {exc}"]
        for kind, entry in templates.items():
            if kind not in values_by_kind:
                failures.append(f"{kind}: chọn loại này để áp mẫu")
                continue
            values, filename = values_by_kind[kind]
            destination = out / filename.replace(".docx", "-template.docx")
            try:
                if os.path.lexists(destination):
                    raise FileExistsError(f"Tệp đích đã tồn tại: {destination}")
                staged = staging / destination.name
                apply_template(tool, template_map, entry, kind, staged, values, audience=audience)
                publish_new(staged, destination)
            except (OSError, ValueError, KeyError, BadZipFile, ElementTree.ParseError, subprocess.TimeoutExpired) as exc:
                failures.append(f"{kind}: {exc}")
                continue
            written.append(destination)
    return written, failures


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    for name in ("validate", "import-legacy", "publish"):
        command = actions.add_parser(name)
        command.add_argument("source", type=Path, help="LESSON-PLAN.md or its directory")
        if name == "import-legacy":
            command.add_argument("--output", required=True, type=Path)
        if name == "publish":
            destination = command.add_mutually_exclusive_group()
            destination.add_argument("--output-dir", type=Path)
            destination.add_argument("--workspace", type=Path, help="root with the workspace README")
            command.add_argument("--audience", required=True, choices=("learner", "instructor"))
            command.add_argument("--types", nargs="+", choices=ARTIFACTS)
            command.add_argument("--template-map", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.action == "validate":
            plan = load_plan(args.source)
            print(f"{plan.course_id} r{plan.revision}: {plan.status}, {len(plan.sessions)} sessions, {plan.minutes} minutes")
        elif args.action == "import-legacy":
            print(import_legacy(args.source, args.output))
        else:
            out = args.output_dir or find_path(
                "materials", repo=Path(__file__).resolve().parents[3], environ=dict(os.environ),
                explicit=args.workspace, allow_learners=False,
            )
            paths, failures = publish(args.source, out, args.audience, args.types, args.template_map)
            for path in paths:
                print(path)
            if failures:
                for failure in failures:
                    print(f"Mẫu: {failure}", file=sys.stderr)
                return 2
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="backslashreplace")
    sys.stderr.reconfigure(errors="backslashreplace")
    raise SystemExit(main())
