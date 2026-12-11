#!/usr/bin/env python3
"""Validate Academy project feedback and export confirmed local Word or email drafts."""

import argparse
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from datetime import datetime
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

from scoring import CURRENT_SCHEMA, ReviewNotConfirmed, evaluate, load_confirmed


def assert_gate_passed(data):
    if not isinstance(data, dict) or data.get("review_gate") != "passed":
        raise ReviewNotConfirmed(["review_gate"])


EN_CONTENT_KEYS = ("overview_en", "strengths_en", "weaknesses_en", "improvements_en",
                   "knowledge_gaps_en", "detailed_comments_en", "email_summary_en")

LANGS = ("vi", "en", "bilingual")

# ============================================================
# Document color palette
# ============================================================
COLOR_PRIMARY = RGBColor(0x1F, 0x4E, 0x79)
COLOR_SECONDARY = RGBColor(0x2E, 0x75, 0xB6)
COLOR_SUCCESS = RGBColor(0x2E, 0x7D, 0x32)
COLOR_DANGER = RGBColor(0xC6, 0x28, 0x28)
COLOR_WARNING = RGBColor(0xED, 0x6C, 0x02)
COLOR_GRAY = RGBColor(0x6C, 0x75, 0x7D)

SEVERITY_ICON = {
    "nghiem_trong": "🔴", "critical": "🔴",
    "can_luu_y": "🟡", "warning": "🟡",
    "nice": "🔵", "info": "🔵", "nice_to_have": "🔵",
}

TEXT = {
    "vi": {
        "axis": {
            "requirement": "1. Đáp ứng yêu cầu đề bài",
            "technical": "2. Độ đúng và chất lượng thực hiện",
            "insight": "3. Phân tích, lập luận và minh chứng",
            "presentation": "4. Trình bày & Truyền đạt",
            "polish": "5. Hoàn thiện và khả năng tái sử dụng",
        },
        "priority": {"cao": "🔴 Cao", "trung_binh": "🟡 Trung bình", "thap": "🔵 Thấp"},
        "score_title": "BẢNG TỔNG QUAN ĐIỂM", "axis_hdr": "Trục đánh giá", "score_hdr": "Điểm",
        "total": "TỔNG ĐIỂM",
        "s1": "1. ĐÁNH GIÁ TỔNG QUAN", "s1_empty": "Chưa có nội dung tổng quan.",
        "s2": "2. ĐIỂM MẠNH", "s2_empty": "Không có điểm mạnh nổi bật được ghi nhận.",
        "s3": "3. ĐIỂM YẾU & CẦN CẢI THIỆN", "s3_empty": "Không có điểm yếu đáng kể được ghi nhận.",
        "fix": "→ Cách fix: ",
        "s4": "4. ĐỀ XUẤT NÂNG CẤP & KIẾN THỨC BỔ SUNG", "s4_empty": "Chưa có gợi ý nâng cấp cụ thể.",
        "s5": "5. LỖ HỔNG KIẾN THỨC CẦN LẤP", "s5_empty": "Không phát hiện lỗ hổng kiến thức nghiêm trọng.",
        "gap_hdr": ["Lỗ hổng kiến thức", "Ưu tiên", "Resource đề xuất"],
        "s6": "6. NHẬN XÉT CHI TIẾT TỪNG PHẦN", "s6_empty": "Chưa có nhận xét chi tiết theo từng phần.",
        "good": "✅ Điểm mạnh:", "bad": "🔸 Cần cải thiện:",
        "appx": "PHỤ LỤC — EMAIL TỔNG QUÁT",
        "appx_note": "📧 Sẵn sàng copy-paste để gửi học viên / HR doanh nghiệp.",
        "email_empty": "Chưa có nội dung email.",
        "part": "PHẦN I — BÁO CÁO ĐÁNH GIÁ (TIẾNG VIỆT)",
    },
    "en": {
        "axis": {
            "requirement": "1. Project Requirements Alignment",
            "technical": "2. Accuracy & Quality of Implementation",
            "insight": "3. Analysis, Reasoning & Evidence",
            "presentation": "4. Presentation & Communication",
            "polish": "5. Completion & Reusability",
        },
        "priority": {"cao": "🔴 High", "trung_binh": "🟡 Medium", "thap": "🔵 Low"},
        "score_title": "SCORE SUMMARY", "axis_hdr": "Evaluation Axis", "score_hdr": "Score",
        "total": "TOTAL SCORE",
        "s1": "1. OVERALL EVALUATION", "s1_empty": "No overall evaluation available.",
        "s2": "2. KEY STRENGTHS", "s2_empty": "No outstanding strengths recorded.",
        "s3": "3. WEAKNESSES & AREAS FOR IMPROVEMENT", "s3_empty": "No notable weaknesses recorded.",
        "fix": "→ How to fix: ",
        "s4": "4. ACTIONABLE RECOMMENDATIONS", "s4_empty": "No specific upgrade recommendations provided.",
        "s5": "5. KNOWLEDGE GAPS TO BRIDGE", "s5_empty": "No severe knowledge gaps identified.",
        "gap_hdr": ["Knowledge Gap", "Priority", "Recommended Resource"],
        "s6": "6. DETAILED COMPONENT COMMENTS", "s6_empty": "No detailed component comments available.",
        "good": "✅ Strengths:", "bad": "🔸 Areas for Improvement:",
        "appx": "APPENDIX — SUMMARY EMAIL",
        "appx_note": "📧 Ready to copy-paste for student/HR communications.",
        "email_empty": "No email summary available.",
        "part": "PART II — EVALUATION REPORT (ENGLISH)",
    },
}

COVER = {
    "vi": ("BÁO CÁO ĐÁNH GIÁ DỰ ÁN HỌC VIÊN", ["Học viên", "Khóa học", "Giảng viên đánh giá", "Ngày đánh giá"]),
    "en": ("STUDENT PROJECT EVALUATION REPORT", ["Student", "Course", "Instructor", "Date"]),
    "bilingual": ("BÁO CÁO ĐÁNH GIÁ DỰ ÁN HỌC VIÊN\n(STUDENT PROJECT EVALUATION REPORT)",
                  ["Học viên / Student", "Khóa học / Course", "Giảng viên / Instructor", "Ngày / Date"]),
}


def _key(base, lang):
    return base if lang == "vi" else base + "_en"


# ============================================================
# HELPERS
# ============================================================

def set_cell_bg(cell, color_hex):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color_hex)
    tc_pr.append(shd)


def add_section_heading(doc, text, color=COLOR_PRIMARY):
    """Heading section đơn giản — text + gạch dưới navy."""
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.bold = True
    run.font.size = Pt(14)
    run.font.color.rgb = color
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(4)

    p_pr = p._p.get_or_add_pPr()
    p_bdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "8")
    bottom.set(qn("w:space"), "2")
    bottom.set(qn("w:color"), "1F4E79")
    p_bdr.append(bottom)
    p_pr.append(p_bdr)


def add_bullet(doc, text):
    p = doc.add_paragraph(style="List Bullet")
    run = p.add_run(text)
    run.font.size = Pt(11)
    p.paragraph_format.space_after = Pt(2)


def add_empty_note(doc, text):
    p = doc.add_paragraph(text)
    p.runs[0].font.italic = True
    p.runs[0].font.color.rgb = COLOR_GRAY


def _titled_item(doc, item, color):
    """Title in đậm + mô tả lùi lề (strengths/weaknesses dạng dict)."""
    icon = SEVERITY_ICON.get(item.get("severity", ""), "")
    title = ("%s %s" % (icon, item.get("title", ""))).strip()
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run(title)
    run.font.bold = True
    run.font.size = Pt(11)
    run.font.color.rgb = color
    return item.get("detail", item.get("description", ""))


# ============================================================
# SECTION BUILDERS
# ============================================================

def build_cover_page(doc, data, lang="vi"):
    for _ in range(2):
        doc.add_paragraph()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(data.get("organization", ""))
    run.font.bold = True
    run.font.size = Pt(13)
    run.font.color.rgb = COLOR_GRAY

    doc.add_paragraph()

    title, labels = COVER[lang]
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(title)
    run.font.bold = True
    run.font.size = Pt(18 if "\n" in title else 20)
    run.font.color.rgb = COLOR_PRIMARY

    doc.add_paragraph()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(data.get("project_name", "Untitled Project"))
    run.font.bold = True
    run.font.size = Pt(14)
    run.font.italic = True
    run.font.color.rgb = COLOR_SECONDARY

    for _ in range(3):
        doc.add_paragraph()

    info_table = doc.add_table(rows=4, cols=2)
    info_table.alignment = WD_ALIGN_PARAGRAPH.CENTER
    values = [
        data.get("student_name", "—"), data.get("course_name", "—"),
        data.get("instructor_name", "—"),
        data.get("evaluation_date") or datetime.now().strftime("%d/%m/%Y"),
    ]
    for i, (label, value) in enumerate(zip(labels, values)):
        row = info_table.rows[i]
        row.cells[0].text = label
        row.cells[1].text = value
        for cell in row.cells:
            for para in cell.paragraphs:
                for run in para.runs:
                    run.font.size = Pt(11)
        row.cells[0].paragraphs[0].runs[0].font.bold = True
        row.cells[0].paragraphs[0].runs[0].font.color.rgb = COLOR_PRIMARY
        set_cell_bg(row.cells[0], "F5F5F5")

    doc.add_page_break()


def build_score_summary(doc, data, lang="vi"):
    t = TEXT[lang]
    add_section_heading(doc, t["score_title"])

    scores = data.get("scores", {})
    total = data.get("total_score", 0)
    grade = data.get("grade", "—") if lang == "vi" else data.get("grade_en", data.get("grade", "—"))

    table = doc.add_table(rows=len(scores) + 2, cols=3)
    table.style = "Light Grid Accent 1"

    hdr = table.rows[0]
    hdr.cells[0].text = t["axis_hdr"]
    hdr.cells[1].text = t["score_hdr"]
    hdr.cells[2].text = "%"
    for cell in hdr.cells:
        for para in cell.paragraphs:
            for run in para.runs:
                run.font.bold = True
                run.font.color.rgb = COLOR_PRIMARY
                run.font.size = Pt(11)
        set_cell_bg(cell, "E7F0F9")

    for i, (key, axis_data) in enumerate(scores.items(), start=1):
        row = table.rows[i]
        score = axis_data.get("score", 0)
        max_score = axis_data.get("max", 0)
        pct = round((score / max_score * 100), 1) if max_score else 0

        row.cells[0].text = axis_data.get("label") or t["axis"].get(key, key)
        row.cells[1].text = f"{score}/{max_score}"
        row.cells[2].text = f"{pct}%"
        for cell in row.cells:
            for para in cell.paragraphs:
                for run in para.runs:
                    run.font.size = Pt(11)

    total_row = table.rows[-1]
    total_row.cells[0].text = t["total"]
    total_row.cells[1].text = f"{total}/{data.get('total_max', 100)}"
    total_row.cells[2].text = grade
    for cell in total_row.cells:
        set_cell_bg(cell, "1F4E79")
        for para in cell.paragraphs:
            for run in para.runs:
                run.font.bold = True
                run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                run.font.size = Pt(12)


def build_overview(doc, data, lang="vi"):
    t = TEXT[lang]
    add_section_heading(doc, t["s1"])
    p = doc.add_paragraph()
    run = p.add_run(data.get(_key("overview", lang)) or t["s1_empty"])
    run.font.size = Pt(11)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(6)


def build_strengths(doc, data, lang="vi"):
    t = TEXT[lang]
    add_section_heading(doc, t["s2"], color=COLOR_SUCCESS)
    items = data.get(_key("strengths", lang), [])
    if not items:
        return add_empty_note(doc, t["s2_empty"])
    for item in items:
        if not isinstance(item, dict):
            add_bullet(doc, str(item))
            continue
        desc = _titled_item(doc, item, COLOR_PRIMARY)
        if desc:
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(1.2)
            p.paragraph_format.space_after = Pt(6)
            run = p.add_run(desc)
            run.font.size = Pt(10)
            run.font.color.rgb = COLOR_GRAY


def build_weaknesses(doc, data, lang="vi"):
    t = TEXT[lang]
    add_section_heading(doc, t["s3"], color=COLOR_DANGER)
    items = data.get(_key("weaknesses", lang), [])
    if not items:
        return add_empty_note(doc, t["s3_empty"])
    for item in items:
        if not isinstance(item, dict):
            add_bullet(doc, str(item))
            continue
        desc = _titled_item(doc, item, COLOR_DANGER)
        fix = item.get("fix", "")
        if desc:
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(1.2)
            p.paragraph_format.space_after = Pt(6 if not fix else 0)
            run = p.add_run(desc)
            run.font.size = Pt(10)
            run.font.color.rgb = COLOR_GRAY
        if fix:
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(1.2)
            p.paragraph_format.space_after = Pt(6)
            run = p.add_run(t["fix"])
            run.font.bold = True
            run.font.size = Pt(10)
            run.font.color.rgb = COLOR_SUCCESS
            run = p.add_run(fix)
            run.font.size = Pt(10)


def build_improvements(doc, data, lang="vi"):
    t = TEXT[lang]
    add_section_heading(doc, t["s4"], color=COLOR_SECONDARY)
    items = data.get(_key("improvements", lang), [])
    if not items:
        return add_empty_note(doc, t["s4_empty"])
    for item in items:
        if isinstance(item, dict):
            text = f"{item.get('title', '')}: {item.get('detail', item.get('description', ''))}"
            if item.get("resource"):
                text += f" ({item['resource']})"
        else:
            text = str(item)
        add_bullet(doc, text)


def build_knowledge_gaps(doc, data, lang="vi"):
    t = TEXT[lang]
    add_section_heading(doc, t["s5"], color=COLOR_WARNING)
    gaps = data.get(_key("knowledge_gaps", lang), [])
    if not gaps:
        return add_empty_note(doc, t["s5_empty"])

    table = doc.add_table(rows=len(gaps) + 1, cols=3)
    table.style = "Light Grid Accent 2"
    hdr = table.rows[0]
    for i, h in enumerate(t["gap_hdr"]):
        hdr.cells[i].text = h
        for para in hdr.cells[i].paragraphs:
            for run in para.runs:
                run.font.bold = True
                run.font.color.rgb = COLOR_PRIMARY
                run.font.size = Pt(11)
        set_cell_bg(hdr.cells[i], "FFF4E5")

    for i, gap in enumerate(gaps, 1):
        row = table.rows[i]
        row.cells[0].text = gap.get("gap", "")
        priority = gap.get("priority", "trung_binh")
        row.cells[1].text = t["priority"].get(priority, priority)
        row.cells[2].text = gap.get("resource", "")
        for cell in row.cells:
            for para in cell.paragraphs:
                for run in para.runs:
                    run.font.size = Pt(10)


def build_detailed_comments(doc, data, lang="vi"):
    t = TEXT[lang]
    add_section_heading(doc, t["s6"])
    comments = data.get(_key("detailed_comments", lang), [])
    if not comments:
        return add_empty_note(doc, t["s6_empty"])

    for item in comments:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(2)
        run = p.add_run(f"▸ {item.get('section', '')}")
        run.font.bold = True
        run.font.size = Pt(12)
        run.font.color.rgb = COLOR_PRIMARY

        for key, label_key, color in (("strengths", "good", COLOR_SUCCESS),
                                      ("improvements", "bad", COLOR_DANGER)):
            bullets = item.get(key, [])
            if not bullets:
                continue
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.3)
            p.paragraph_format.space_after = Pt(0)
            run = p.add_run(t[label_key])
            run.font.bold = True
            run.font.size = Pt(10)
            run.font.color.rgb = color
            for b in bullets:
                bp = doc.add_paragraph(style="List Bullet")
                bp.paragraph_format.left_indent = Cm(1.2)
                bp.paragraph_format.space_after = Pt(1)
                run = bp.add_run(b)
                run.font.size = Pt(10)


def build_email_appendix(doc, data, lang="vi"):
    t = TEXT[lang]
    doc.add_page_break()
    add_section_heading(doc, t["appx"])
    p = doc.add_paragraph()
    run = p.add_run(t["appx_note"])
    run.font.italic = True
    run.font.color.rgb = COLOR_GRAY
    run.font.size = Pt(10)

    email_text = data.get(_key("email_summary", lang)) or t["email_empty"]
    table = doc.add_table(rows=1, cols=1)
    table.style = "Light Shading Accent 1"
    cell = table.rows[0].cells[0]
    cell.text = ""
    for line in email_text.split("\n"):
        p = cell.add_paragraph()
        run = p.add_run(line)
        run.font.name = "Calibri"
        run.font.size = Pt(11)
    first_para = cell.paragraphs[0]
    if not first_para.text.strip():
        first_para._element.getparent().remove(first_para._element)


# ============================================================
# DOCUMENT
# ============================================================

def _new_document():
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)
    for section in doc.sections:
        section.top_margin = Cm(2)
        section.bottom_margin = Cm(2)
        section.left_margin = Cm(2.2)
        section.right_margin = Cm(2.2)
    return doc


def _build_body(doc, data, lang):
    build_score_summary(doc, data, lang)
    if rubric := data.get("rubric_version"):
        rubric_label = "Phiên bản rubric" if lang == "vi" else "Rubric version"
        confirmed = "Giảng viên đã xác nhận" if lang == "vi" else "Instructor confirmed"
        doc.add_paragraph(f"{rubric_label} · {rubric} · {confirmed}")
    if data.get("pass_score") is not None:
        label = "Ngưỡng đạt" if lang == "vi" else "Pass score"
        doc.add_paragraph(f"{label} · {data['pass_score']}")
    if data.get("schema") == CURRENT_SCHEMA:
        add_section_heading(doc, "Minh chứng theo tiêu chí" if lang == "vi" else "Evidence by criterion")
        for key, entry in data["scores"].items():
            label = entry.get("label") or TEXT[lang]["axis"].get(key, key)
            doc.add_heading(label, level=2)
            doc.add_paragraph(entry["comment"])
            for item in entry["evidence"]:
                if item.get("verified") is False:
                    continue
                paragraph = f"{item['artifact_type']} · {item['evidence_ref']} · {item['observation']}"
                if item.get("limitations"):
                    paragraph += f" ({item['limitations']})"
                doc.add_paragraph(paragraph)
    build_overview(doc, data, lang)
    build_strengths(doc, data, lang)
    build_weaknesses(doc, data, lang)
    build_improvements(doc, data, lang)
    build_knowledge_gaps(doc, data, lang)
    build_detailed_comments(doc, data, lang)
    build_email_appendix(doc, data, lang)


def _part_banner(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(15)
    p.paragraph_format.space_after = Pt(15)
    run = p.add_run(text)
    run.font.bold = True
    run.font.size = Pt(15)
    run.font.color.rgb = COLOR_PRIMARY
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER


def render_document(data, lang="vi"):
    """Dựng Word trong BỘ NHỚ (chưa ghi file). Chỉ nhận dữ liệu đã qua cổng (review_gate == 'passed').
    Dữ liệu có ký tự điều khiển làm python-docx raise ValueError ngay ở đây, trước khi ghi bất kỳ file nào."""
    if lang not in LANGS:
        raise ValueError("lang phai la mot trong %s" % (LANGS,))
    assert_gate_passed(data)
    doc = _new_document()
    build_cover_page(doc, data, lang)
    if lang == "bilingual":
        _part_banner(doc, TEXT["vi"]["part"])
        _build_body(doc, data, "vi")
        doc.add_page_break()
        _part_banner(doc, TEXT["en"]["part"])
        _build_body(doc, data, "en")
    else:
        _build_body(doc, data, lang)
    return doc


def build_document(data, output_path, lang="vi"):
    """Dựng Word theo ngôn ngữ rồi ghi file."""
    doc = render_document(data, lang)
    save_new(Path(output_path), doc.save)
    print(f"[OK] Created {lang} evaluation file: {output_path}")


def check_english_content(data, lang, allow_missing_en=False):
    """--lang en|bilingual ma khong co khoa _en nao: canh bao va tu choi (tru khi allow_missing_en)."""
    if lang == "vi" or any(k in data for k in EN_CONTENT_KEYS):
        return
    msg = ("--lang %s nhung evaluation khong co khoa _en nao (%s...): ban tieng Anh se rong." %
           (lang, ", ".join(EN_CONTENT_KEYS[:2])))
    if not allow_missing_en:
        raise ValueError(msg + " Them noi dung _en hoac dung --allow-missing-en.")
    print("Warning: " + msg, file=sys.stderr)


def load_gated_data(input_path, evaluation_date=""):
    with Path(input_path).open(encoding="utf-8-sig") as input_file:
        return load_confirmed(json.load(input_file), evaluation_date)


def save_new(destination, write):
    """Write only a new destination, and leave the path uncreated if rendering fails."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".academy-", dir=destination.parent) as scratch:
        staged = Path(scratch) / destination.name
        write(staged)
        os.link(staged, destination)


def export_docx(input_path, output_path, lang="vi", allow_missing_en=False):
    data = load_gated_data(input_path, datetime.now().strftime("%d/%m/%Y"))
    check_english_content(data, lang, allow_missing_en)
    build_document(data, output_path, lang)


def export_email(input_path, output_path, lang="vi", allow_missing_en=False):
    data = load_gated_data(input_path)
    check_english_content(data, lang, allow_missing_en)
    languages = ("vi", "en") if lang == "bilingual" else (lang,)
    chunks = [data.get(_key("email_summary", lg)) or TEXT[lg]["email_empty"] for lg in languages]
    content = "\n\n----------\n\n".join(chunks) + "\n"
    save_new(Path(output_path), lambda path: path.write_text(content, encoding="utf-8"))


def export_review_docx(review_path, output_path, bilingual=True, lang=None):
    export_docx(review_path, output_path, lang or ("bilingual" if bilingual else "vi"))


def export_review_email(review_path, output_path):
    export_email(review_path, output_path, "bilingual")


def workspace_outputs(args):
    repo = Path(__file__).resolve().parents[3]
    resolver = repo / "skills" / "course-design" / "scripts" / "academy_paths.py"
    if not resolver.is_file():
        raise ValueError("Cần cài skill course-design cùng project-grading để phân giải workspace.")
    spec = spec_from_file_location("_academy_grading_paths", resolver)
    paths = module_from_spec(spec)
    spec.loader.exec_module(paths)

    environ = dict(os.environ)
    selected = args.workspace or any(environ.get(name) for name in (
        "WS_AGENT_ACADEMY_TEAM", "ACADEMY_WORK", "OPCOS_ROOT", "OPCOS_WORKSPACES",
    ))
    root = None
    if selected:
        root = paths.find_path("grading", repo=repo, environ=environ, explicit=args.workspace, allow_learners=False)
        if root.exists() and not root.is_dir():
            raise ValueError(f"Thư mục chấm không hợp lệ: {root}")

    def path_for(path):
        if path is None:
            return None
        if root is not None and not path.is_absolute():
            path = root / path
        path = paths.safe_path(path)
        if root is not None and (path == root or not path.is_relative_to(root)):
            raise ValueError(f"Tệp kết quả phải nằm trong thư mục chấm: {root}")
        return path

    return path_for(args.output), path_for(args.email_out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="Source grading JSON")
    parser.add_argument("--output", type=Path, help="New Word report")
    parser.add_argument("--email-out", type=Path, help="New local email draft")
    parser.add_argument("--workspace", type=Path, help="Workspace root with an Academy README")
    parser.add_argument("--check", action="store_true", help="Validate a new-format draft and report missing evidence")
    parser.add_argument("--lang", choices=LANGS, help="vi (default) | en | bilingual")
    parser.add_argument("--bilingual", action="store_true", help="Alias of --lang bilingual")
    parser.add_argument("--allow-missing-en", action="store_true")
    args = parser.parse_args(argv)
    lang = args.lang or ("bilingual" if args.bilingual else "vi")
    if args.check and (args.output or args.email_out):
        parser.error("--check validates a draft without writing exports")
    if not (args.check or args.output or args.email_out):
        parser.error("supply --check, --output and/or --email-out")

    try:
        if args.check:
            review, missing = evaluate(json.loads(args.input.read_text(encoding="utf-8-sig")))
            status = "confirmed" if review.get("confirmed") is True and not missing else "draft"
            print(f"{status} · rubric {review['rubric_version']}")
            if missing:
                print(f"Cần kiểm: {', '.join(missing)}")
            else:
                print(f"{review['total_score']}/{review['total_max']}")
        if args.output or args.email_out:
            output, email_out = workspace_outputs(args)
            if output:
                export_docx(args.input, output, lang, args.allow_missing_en)
            if email_out:
                export_email(args.input, email_out, lang, args.allow_missing_en)
    except ReviewNotConfirmed as exc:
        print(f"Cần xác nhận hoặc bổ sung minh chứng: {exc}", file=sys.stderr)
        return 2
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        print(f"Dữ liệu chấm không hợp lệ: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="backslashreplace")
    sys.stderr.reconfigure(errors="backslashreplace")
    raise SystemExit(main())
