#!/usr/bin/env python3
"""
batch_review.py — Chèn comment hàng loạt cho nhiều resume trong 1 lần chạy.

Dùng khi review cả cohort (vd cohort `<cohort>` có 8 mentee). Ưu điểm so với
add_comments.py: báo cáo anchor KHÔNG khớp cho từng bạn -> không bị "mất comment
âm thầm", và in bảng tổng kết.

Cách dùng:
    python batch_review.py comments_all.json /duong/dan/thu/muc/resume

`comments_all.json` là JSON thuần (KHÔNG phải file .py — script không bao giờ chạy mã từ file đầu vào,
vì anchor được chép từ CV là dữ liệu không tin cậy):
    {
      "comments": {
        "Ten Mentee": [
          {"overview": "Comment tổng quan ... Đánh giá: X/10 ..."},
          {"anchor": "chuỗi text có trong resume", "comment": "...", "match": "first"}
        ]
      },
      "files": {"Ten Mentee": "ten-file-khac.docx"}
    }
Tên key trong "comments" phải khớp tên file: "Ten Mentee" -> "Ten Mentee Resume.docx"
(hoặc khai "files" để map thủ công; "files" là tuỳ chọn, chỉ nhận tên file, không nhận đường dẫn).
Hình sai -> lỗi rõ và mã thoát 2, không ghi file nào.

QUY TẮC CHỌN ANCHOR:
 - Chọn chuỗi DUY NHẤT trong resume. Tránh từ chung như "Skills", "Experience"
   nếu chúng xuất hiện nhiều nơi.
 - Luôn DUMP paragraph text trước khi soạn anchor:
       python -c "from docx import Document;[print(i,p.text[:70]) for i,p in enumerate(Document('f.docx').paragraphs) if p.text.strip()]"
 - Anchor nên lấy 4-8 từ đầu của bullet/dòng cần neo.
"""
import sys, os, json
from docx import Document

AUTHOR = os.environ.get("ACADEMY_REVIEWER_NAME", "Mentor")
INITIALS = os.environ.get("ACADEMY_REVIEWER_INITIALS", "GV")


class BadCommentsFile(ValueError):
    """File comments không phải JSON đúng hình."""


def _is_name(v):
    return isinstance(v, str) and v.strip() != ""


def _is_safe_filename(v):
    """Tên file thuần: không dấu gạch chéo, gạch ngược, ':' (chặn cả NTFS ADS), '..', ký tự điều khiển, đường tuyệt đối."""
    return (_is_name(v) and not any(c in v for c in ("/", chr(92), ":")) and ".." not in v
            and not any(ord(c) < 32 or ord(c) == 127 for c in v) and not os.path.isabs(v))


def is_inside(folder, path):
    """realpath(path) nằm dưới realpath(folder)."""
    base = os.path.normcase(os.path.realpath(folder))
    target = os.path.normcase(os.path.realpath(path))
    return os.path.commonpath([base, target]) == base and target != base


def load_comments(path):
    """Đọc comments JSON, kiểm hình. Không exec/import file người dùng. Trả (C, FILES)."""
    if not str(path).lower().endswith(".json"):
        raise BadCommentsFile("file comments phai la JSON (.json), khong chap nhan file .py: %s" % path)
    try:
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
    except (OSError, ValueError, RecursionError) as e:
        raise BadCommentsFile("khong doc duoc JSON: %s" % type(e).__name__)
    if not isinstance(raw, dict) or not isinstance(raw.get("comments"), dict):
        raise BadCommentsFile('goc JSON phai la object co khoa "comments" (dict ten -> list)')
    C = raw["comments"]
    for name, items in C.items():
        if not _is_safe_filename(name):
            raise BadCommentsFile('ten mentee %r khong phai ten file thuan (khong dau gach cheo, gach nguoc, hai cham, .. hay ky tu dieu khien)' % name)
        if not isinstance(items, list):
            raise BadCommentsFile('"comments[%s]" phai la list' % name)
        for it in items:
            if not isinstance(it, dict):
                raise BadCommentsFile("moi muc cua %s phai la object" % name)
            if "overview" in it:
                if not _is_name(it["overview"]):
                    raise BadCommentsFile("overview cua %s phai la chuoi" % name)
                continue
            if not _is_name(it.get("anchor")) or not isinstance(it.get("comment"), str):
                raise BadCommentsFile("muc cua %s can anchor va comment dang chuoi" % name)
            if it.get("match", "first") not in ("first", "all"):
                raise BadCommentsFile('match cua %s phai la "first" hoac "all"' % name)
    FILES = raw.get("files")
    if FILES is not None:
        if not isinstance(FILES, dict):
            raise BadCommentsFile('"files" phai la dict ten -> ten file')
        for k, v in FILES.items():
            if not _is_safe_filename(v):
                raise BadCommentsFile('"files[%s]" chi nhan ten file, khong nhan duong dan' % k)
    return C, FILES


def runs_for(doc, anchor, match="first"):
    hits = []
    for p in doc.paragraphs:
        if anchor.lower() in p.text.lower():
            rs = [r for r in p.runs if r.text.strip()] or p.runs
            if rs:
                hits.append(rs)
                if match != "all":
                    break
    if not hits:  # tìm thêm trong bảng
        for t in doc.tables:
            for row in t.rows:
                for cell in row.cells:
                    for p in cell.paragraphs:
                        if anchor.lower() in p.text.lower():
                            rs = [r for r in p.runs if r.text.strip()] or p.runs
                            if rs:
                                return [rs]
    return hits


def main(comments_json, folder):
    try:
        C, FILES = load_comments(comments_json)
    except BadCommentsFile as e:
        print("Loi file comments: %s" % e, file=sys.stderr)
        return 2
    rows = []
    for name, items in C.items():
        fname = (FILES or {}).get(name, f"{name} Resume.docx")
        path = os.path.join(folder, fname)
        if not is_inside(folder, path):
            print("Loi: %r nam ngoai thu muc resume" % fname, file=sys.stderr)
            return 2
        if not os.path.exists(path):
            rows.append((name, 0, ["FILE NOT FOUND: " + fname]))
            continue
        doc = Document(path)
        added, missed = 0, []
        for it in items:
            if "overview" in it:
                first = next((p for p in doc.paragraphs if p.text.strip()), None)
                if first and first.runs:
                    doc.add_comment(first.runs, text=it["overview"],
                                    author=AUTHOR, initials=INITIALS)
                    added += 1
                else:
                    missed.append("OVERVIEW")
                continue
            groups = runs_for(doc, it["anchor"], it.get("match", "first"))
            if not groups:
                missed.append(it["anchor"][:40])
                continue
            for rs in groups:
                doc.add_comment(rs, text=it["comment"],
                                author=AUTHOR, initials=INITIALS)
                added += 1
        out = os.path.splitext(path)[0] + "_reviewed.docx"
        if not is_inside(folder, out):
            print("Loi: dau ra %r nam ngoai thu muc resume" % out, file=sys.stderr)
            return 2
        doc.save(out)
        rows.append((name, added, missed))

    print(f"\n{'MENTEE':22s} {'COMMENTS':>9s}  STATUS")
    print("-" * 70)
    for name, added, missed in rows:
        status = "OK" if not missed else "MISSED: " + ", ".join(missed)
        print(f"{name:22s} {added:9d}  {status}")
    bad = [r for r in rows if r[2]]
    print("-" * 70)
    print(f"Tổng: {sum(r[1] for r in rows)} comment / {len(rows)} file"
          + (f" — ⚠ {len(bad)} file có anchor lỗi, kiểm tra lại!" if bad else " — tất cả anchor khớp ✔"))
    return 0


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):
        if hasattr(_s, "reconfigure"):
            _s.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    sys.exit(main(sys.argv[1], sys.argv[2]))
