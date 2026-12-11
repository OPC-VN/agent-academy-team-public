import os
import subprocess
import sys
import tempfile
import unittest

from . import helpers

try:
    import yaml  # noqa: F401
    HAVE_YAML = True
except ImportError:  # pragma: no cover
    HAVE_YAML = False
try:
    import openpyxl
    HAVE_XL = True
except ImportError:  # pragma: no cover
    HAVE_XL = False

SCRIPT = os.path.join(helpers.SCRIPTS_DIR, "flashcards.py")


def run_build(src, out_dir, *extra):
    return subprocess.run(
        [sys.executable, "-B", SCRIPT, "build", "--in", src, "--out-dir", out_dir,
         "--today", "2026-12-04", *extra],
        capture_output=True, text=True, encoding="utf-8",
    )


@unittest.skipUnless(HAVE_YAML, "cần gói PyYAML (yaml)")
@unittest.skipUnless(HAVE_XL, "cần gói openpyxl")
class BuildTest(unittest.TestCase):
    def test_build_outputs(self):
        with tempfile.TemporaryDirectory() as out:
            r = run_build(helpers.CARDS, out)
            self.assertEqual(r.returncode, 0, r.stderr)
            wb = openpyxl.load_workbook(os.path.join(out, "deck.xlsx"))
            ws = wb["FLASHCARD"]
            rows = list(ws.iter_rows(values_only=True))
            self.assertEqual(
                list(rows[0]),
                ["Card_ID", "Front", "Back", "Concept", "Source", "Difficulty", "Next_Review"],
            )
            self.assertEqual(len(rows) - 1, 3)
            self.assertEqual(rows[3][0], "FC003")  # thẻ thiếu Card_ID được đánh mã tự động
            self.assertEqual(rows[1][6], "2026-12-04")
            wb.close()
            with open(os.path.join(out, "deck.html"), encoding="utf-8") as f:
                html = f.read()
            self.assertNotIn("http://", html)
            self.assertNotIn("https://", html)
            self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html)
            self.assertNotIn("<script", html.lower())

    def test_deck_tsv(self):
        with tempfile.TemporaryDirectory() as out:
            r = run_build(helpers.CARDS, out)
            self.assertEqual(r.returncode, 0, r.stderr)
            with open(os.path.join(out, "deck.tsv"), encoding="utf-8", newline="") as f:
                data = f.read()
            all_lines = [ln for ln in data.split("\n") if ln]
            self.assertEqual(all_lines[:3], ["#separator:tab", "#html:true", "#tags column:3"])
            lines = all_lines[3:]
            self.assertEqual(len(lines), 3)
            for line in lines:
                self.assertEqual(line.count("\t"), 2, line)  # Front, Back, tags
            self.assertIn("<br>", lines[2])  # xuống dòng trong ô thành <br>
            self.assertNotIn("<script>", data)
            self.assertIn("DAX_cơ_bản", lines[0])

    def test_formula_like_text_stays_string(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "f.yaml")
            with open(src, "w", encoding="utf-8") as f:
                f.write("cards:\n  - Front: '=HYPERLINK(\"x\")'\n    Back: '=SUM(A1:A3)'\n")
            out = os.path.join(tmp, "out")
            r = run_build(src, out)
            self.assertEqual(r.returncode, 0, r.stderr)
            wb = openpyxl.load_workbook(os.path.join(out, "deck.xlsx"))
            ws = wb["FLASHCARD"]
            for cell in (ws["B2"], ws["C2"]):
                self.assertEqual(cell.data_type, "s", cell.value)
            self.assertEqual(ws["C2"].value, "=SUM(A1:A3)")
            wb.close()

    def test_out_dir_is_file_exit_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            blocker = os.path.join(tmp, "blocker")
            with open(blocker, "w", encoding="utf-8") as f:
                f.write("x")
            r = run_build(helpers.CARDS, blocker)
            self.assertEqual(r.returncode, 2)
            self.assertIn("LỖI", r.stderr)
            self.assertEqual(len(r.stderr.strip().splitlines()), 1)

    def test_no_temp_files_left(self):
        with tempfile.TemporaryDirectory() as out:
            self.assertEqual(run_build(helpers.CARDS, out).returncode, 0)
            self.assertEqual(sorted(os.listdir(out)), ["deck.html", "deck.tsv", "deck.xlsx"])

    def test_build_bad_input_exit_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = os.path.join(tmp, "bad.yaml")
            with open(bad, "w", encoding="utf-8") as f:
                f.write("cards:\n  - Back: thiếu mặt trước\n")
            out = os.path.join(tmp, "out")
            r = run_build(bad, out)
            self.assertEqual(r.returncode, 2)
            for name in ("deck.xlsx", "deck.html", "deck.tsv"):
                self.assertFalse(os.path.exists(os.path.join(out, name)))

    def test_missing_file_exit_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = run_build(os.path.join(tmp, "none.yaml"), os.path.join(tmp, "o"))
            self.assertEqual(r.returncode, 2)


if __name__ == "__main__":
    unittest.main()
