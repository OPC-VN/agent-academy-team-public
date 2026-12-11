#!/usr/bin/env python3
"""Thẻ ghi nhớ: tính lịch ôn SM-2 và xuất bộ thẻ (Excel, HTML một tệp, TSV cho Anki).

Dùng:
    python flashcards.py build --in cards.yaml --out-dir <thư mục> [--today YYYY-MM-DD]

Mã thoát: 0 khi đạt, 2 khi đầu vào sai (không sinh tệp nào).
Không gọi mạng. Cần PyYAML và openpyxl.

Nguồn thuật toán: SM-2 là thuật toán công khai.
"""
import argparse
import html
import math
import os
import sys
from datetime import date, timedelta

COLUMNS = ["Card_ID", "Front", "Back", "Concept", "Source", "Difficulty", "Next_Review"]


class InputError(Exception):
    """Đầu vào thẻ sai: CLI đổi thành mã thoát 2."""


def schedule(ef, interval, reps, grade, today):
    """SM-2. Trả về (ef mới, khoảng cách ngày, số lần đúng liên tiếp, ngày ôn kế)."""
    if not isinstance(grade, int) or isinstance(grade, bool) or not 0 <= grade <= 5:
        raise ValueError("grade phải là số nguyên 0-5, nhận %r" % (grade,))
    q = 5 - grade
    new_ef = max(1.3, ef + 0.1 - q * (0.08 + q * 0.02))
    if grade < 3:
        new_reps, new_interval = 0, 1
    else:
        new_reps = reps + 1
        if new_reps == 1:
            new_interval = 1
        elif new_reps == 2:
            new_interval = 6
        else:
            new_interval = math.ceil(round(interval * new_ef, 9))
    return new_ef, new_interval, new_reps, today + timedelta(days=new_interval)


def load_cards(path, today):
    try:
        import yaml
    except ImportError:
        raise InputError("thiếu gói PyYAML (yaml)")
    try:
        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f)
    except (OSError, yaml.YAMLError) as exc:
        raise InputError("không đọc được %s: %s" % (path, exc))
    raw = data.get("cards") if isinstance(data, dict) else None
    if not isinstance(raw, list) or not raw:
        raise InputError("tệp cần khoá 'cards' là danh sách không rỗng")
    cards = []
    for i, item in enumerate(raw, 1):
        if not isinstance(item, dict):
            raise InputError("thẻ %d không phải ánh xạ khoá-giá trị" % i)
        for key in ("Front", "Back"):
            if not str(item.get(key) or "").strip():
                raise InputError("thẻ %d thiếu khoá %s" % (i, key))
        cards.append({
            "Card_ID": str(item.get("Card_ID") or "FC%03d" % i),
            "Front": str(item["Front"]),
            "Back": str(item["Back"]),
            "Concept": str(item.get("Concept") or ""),
            "Source": str(item.get("Source") or ""),
            "Difficulty": str(item.get("Difficulty") or ""),
            "Next_Review": str(item.get("Next_Review") or today.isoformat()),
        })
    return cards


def write_xlsx(cards, path):
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "FLASHCARD"
    ws.append(COLUMNS)
    for c in cards:
        ws.append([c[k] for k in COLUMNS])
    for row in ws.iter_rows():
        for cell in row:
            if isinstance(cell.value, str):
                cell.data_type = "s"  # chuỗi bắt đầu bằng "=" không thành công thức
    wb.save(path)


def _cell(text):
    return html.escape(text).replace("\n", "<br>")


def write_html(cards, path):
    parts = []
    for c in cards:
        meta = " · ".join(html.escape(x) for x in (c["Concept"], c["Difficulty"], c["Source"]) if x)
        parts.append(
            "<details><summary>%s</summary><p>%s</p><small>%s</small></details>"
            % (_cell(c["Front"]), _cell(c["Back"]), meta)
        )
    doc = (
        '<!DOCTYPE html>\n<html lang="vi"><head><meta charset="utf-8">'
        "<title>Thẻ ghi nhớ</title>"
        "<style>body{font-family:sans-serif;max-width:40rem;margin:2rem auto}"
        "details{border:1px solid #bbb;border-radius:6px;padding:.6rem;margin:.5rem 0}"
        "summary{cursor:pointer;font-weight:bold}small{color:#666}</style></head>"
        "<body><h1>Thẻ ghi nhớ</h1><p>Bấm vào mặt trước để lật thẻ.</p>\n"
        + "\n".join(parts) + "\n</body></html>\n"
    )
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(doc)


def _tsv_field(text):
    return html.escape(text.replace("\t", " ").replace("\r\n", "\n").replace("\r", "\n")).replace("\n", "<br>")


def _tag(text):
    return "_".join(text.split())


def write_tsv(cards, path):
    lines = ["#separator:tab", "#html:true", "#tags column:3"]
    for c in cards:
        tags = " ".join(t for t in (_tag(c["Concept"]), _tag(c["Difficulty"])) if t)
        lines.append("\t".join([_tsv_field(c["Front"]), _tsv_field(c["Back"]), tags]))
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


def build(src, out_dir, today):
    cards = load_cards(src, today)
    os.makedirs(out_dir, exist_ok=True)
    writers = (("deck.xlsx", write_xlsx), ("deck.html", write_html), ("deck.tsv", write_tsv))
    temps = []
    try:
        # ghi cả ba vào tệp tạm, xong cả ba mới đổi tên để ba tệp không lệch nhau
        for name, writer in writers:
            tmp = os.path.join(out_dir, "." + name + ".tmp")
            temps.append((tmp, os.path.join(out_dir, name)))
            writer(cards, tmp)
        for tmp, final in temps:
            os.replace(tmp, final)
    finally:
        for tmp, _ in temps:
            if os.path.exists(tmp):
                os.remove(tmp)
    return len(cards)


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="xuất deck.xlsx, deck.html, deck.tsv")
    b.add_argument("--in", dest="src", required=True)
    b.add_argument("--out-dir", required=True)
    b.add_argument("--today", default=None, help="YYYY-MM-DD, mặc định hôm nay")
    args = p.parse_args(argv)
    try:
        today = date.fromisoformat(args.today) if args.today else date.today()
        n = build(args.src, args.out_dir, today)
    except (InputError, ValueError, OSError) as exc:
        print("LỖI: %s" % str(exc).splitlines()[0], file=sys.stderr)
        return 2
    print("Đã xuất %d thẻ vào %s" % (n, args.out_dir))
    return 0


if __name__ == "__main__":
    sys.exit(main())
