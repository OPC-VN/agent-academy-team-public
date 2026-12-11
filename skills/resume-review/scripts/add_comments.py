#!/usr/bin/env python3
"""
add_comments.py — Chèn comment inline (giọng mentor) vào file resume .docx.

Trả lại học viên đúng 1 file Word có comment margin từng mục + 1 comment "Tổng quan".
Yêu cầu: python-docx >= 1.2.0 (hỗ trợ Document.add_comment).

Cách dùng:
    python add_comments.py <resume.docx> <comments.json> [-o out.docx] [--author "Mentor"] [--initials GV]  (defaults: env ACADEMY_REVIEWER_NAME / ACADEMY_REVIEWER_INITIALS)

comments.json: list các object, mỗi cái:
    {
      "anchor": "chuỗi văn bản có trong resume để neo comment (khớp 1 phần)",
      "comment": "nội dung góp ý",
      "match": "first"          # optional: "first" (mặc định) | "all"
    }
Object đặc biệt cho comment Tổng quan (neo vào đoạn đầu tiên):
    { "overview": "Về tổng thể... Đánh giá: X/10 ..." }

Ví dụ comments.json xem: assets/example_comments.json và references/word-review-guide.md
"""
import argparse, json, os, sys
from docx import Document


def iter_runs_for_anchor(doc, anchor, match="first"):
    """Trả về list run-group (mỗi group là list[Run]) chứa anchor."""
    hits = []
    for p in doc.paragraphs:
        if anchor.lower() in p.text.lower():
            runs = [r for r in p.runs if r.text.strip()] or p.runs
            if runs:
                hits.append(runs)
                if match != "all":
                    break
    # cả trong bảng
    if not hits:
        for t in doc.tables:
            for row in t.rows:
                for cell in row.cells:
                    for p in cell.paragraphs:
                        if anchor.lower() in p.text.lower():
                            runs = [r for r in p.runs if r.text.strip()] or p.runs
                            if runs:
                                hits.append(runs)
                                if match != "all":
                                    return hits
    return hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("resume")
    ap.add_argument("comments_json")
    ap.add_argument("-o", "--out", default=None)
    ap.add_argument("--author", default=os.environ.get("ACADEMY_REVIEWER_NAME", "Mentor"))
    ap.add_argument("--initials", default=os.environ.get("ACADEMY_REVIEWER_INITIALS", "GV"))
    args = ap.parse_args()

    doc = Document(args.resume)
    items = json.load(open(args.comments_json, encoding="utf-8"))

    added, missed = 0, []
    for it in items:
        if "overview" in it:
            first = next((p for p in doc.paragraphs if p.text.strip()), None)
            if first and first.runs:
                doc.add_comment(first.runs, text=it["overview"],
                                author=args.author, initials=args.initials)
                added += 1
            continue
        groups = iter_runs_for_anchor(doc, it["anchor"], it.get("match", "first"))
        if not groups:
            missed.append(it["anchor"])
            continue
        for runs in groups:
            doc.add_comment(runs, text=it["comment"],
                            author=args.author, initials=args.initials)
            added += 1

    out = args.out or args.resume.rsplit(".", 1)[0] + "_reviewed.docx"
    doc.save(out)
    print(f"✔ Đã chèn {added} comment → {out}")
    if missed:
        print("⚠ Không tìm thấy anchor cho:", *[f"\n   - {m}" for m in missed])


if __name__ == "__main__":
    sys.exit(main())
