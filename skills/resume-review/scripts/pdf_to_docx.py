#!/usr/bin/env python3
"""
pdf_to_docx.py — Convert resume PDF sang .docx SẠCH để comment được.

Vì sao không dùng LibreOffice: `soffice --convert-to docx file.pdf` tạo ra
text box (Draw layout) -> KHÔNG chèn comment vào được. Script này trích text
theo layout rồi dựng lại .docx với paragraph/heading/bullet thật.

Cách dùng:
    python pdf_to_docx.py "Resume.pdf" "Resume.docx"

Yêu cầu: pdftotext (poppler-utils), python-docx
"""
import os, re, sys, subprocess
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

BULLET = re.compile(r'^[•●○▪·\-\*]\s*')
CONTROL = re.compile(r'[\x00-\x08\x0b-\x1f\x7f]')  # ký tự điều khiển (XML không chấp nhận)
SECTION = re.compile(r'^[A-Z][A-Z &/\'\-\.]{3,45}$')


def clean(s: str) -> str:
    """Bỏ zero-width, BOM, nbsp; gộp khoảng trắng thừa (giữ 2 space làm dấu tab ảo)."""
    s = s.replace('​', '').replace('﻿', '').replace('\xa0', ' ')
    s = CONTROL.sub('', s)
    return re.sub(r'[ \t]{2,}', '  ', s).rstrip()


def convert(pdf: str, out: str) -> str:
    # Ngoại lệ subprocess DUY NHẤT của resume-review: chỉ gọi `pdftotext`, đường tuyệt đối
    # (tên file bắt đầu bằng '-' không bị hiểu thành cờ), check=True để lỗi không thành docx rỗng.
    txt = subprocess.run(['pdftotext', '-layout', os.path.abspath(pdf), '-'],
                         capture_output=True, text=True, check=True).stdout
    doc = Document()
    st = doc.styles['Normal']
    st.font.name = 'Calibri'
    st.font.size = Pt(10.5)
    for s in doc.sections:
        s.top_margin = s.bottom_margin = Pt(36)
        s.left_margin = s.right_margin = Pt(40)

    first = True
    for raw in txt.split('\n'):
        l = clean(raw).replace('\x0c', '').strip()
        if not l:
            continue

        # Dòng đầu tiên = tên ứng viên
        if first:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(l)
            r.bold = True
            r.font.size = Pt(18)
            first = False
            continue

        # Bullet
        if BULLET.match(l):
            p = doc.add_paragraph(BULLET.sub('', l), style='List Bullet')
            p.paragraph_format.space_after = Pt(2)
            continue

        # Section heading (ALL CAPS, ngắn)
        if SECTION.match(l) and len(l.split()) <= 5:
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(2)
            r = p.add_run(l)
            r.bold = True
            r.font.size = Pt(12)
            r.font.color.rgb = RGBColor(0x1F, 0x38, 0x64)
            continue

        p = doc.add_paragraph(l)
        p.paragraph_format.space_after = Pt(1)

    doc.save(out)
    return out


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    print('✔', convert(sys.argv[1], sys.argv[2]))
