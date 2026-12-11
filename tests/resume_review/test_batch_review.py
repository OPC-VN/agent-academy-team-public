"""RF-S16 / RF-S17: batch_review doc comments tu JSON (khong exec file nguoi dung); pdf_to_docx an toan."""
import ast
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

try:
    import docx
    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS = os.path.join(REPO, "skills", "resume-review", "scripts")
BATCH = os.path.join(SCRIPTS, "batch_review.py")


def run_batch(comments_path, folder):
    return subprocess.run([sys.executable, "-B", BATCH, comments_path, folder],
                          capture_output=True, text=True, encoding="utf-8")


@unittest.skipUnless(HAS_DOCX, "python-docx not installed")
class BatchReviewJson(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = self.tmp.name
        d = docx.Document()
        d.add_paragraph("Nguyen Van A")
        d.add_paragraph("Education at Some University")
        d.save(os.path.join(self.dir, "Nguyen Van A Resume.docx"))

    def _write(self, name, text):
        p = os.path.join(self.dir, name)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
        return p

    def test_valid_json_runs_and_adds_comments(self):
        p = self._write("c.json", json.dumps(
            {"comments": {"Nguyen Van A": [{"overview": "Tong quan"},
                                           {"anchor": "Education", "comment": "Sua muc nay"}]}}))
        r = run_batch(p, self.dir)
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        out = os.path.join(self.dir, "Nguyen Van A Resume_reviewed.docx")
        self.assertTrue(os.path.exists(out))
        self.assertEqual(len(list(docx.Document(out).comments)), 2)

    def test_files_map_in_json(self):
        os.rename(os.path.join(self.dir, "Nguyen Van A Resume.docx"), os.path.join(self.dir, "cv.docx"))
        p = self._write("c.json", json.dumps(
            {"comments": {"Nguyen Van A": [{"anchor": "Education", "comment": "x"}]},
             "files": {"Nguyen Van A": "cv.docx"}}))
        r = run_batch(p, self.dir)
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertTrue(os.path.exists(os.path.join(self.dir, "cv_reviewed.docx")))

    def test_py_file_is_refused_and_not_executed(self):
        marker = os.path.join(self.dir, "PWNED.txt")
        p = self._write("comments_all.py", "open(%r, 'w').write('x')\nC = {}\n" % marker)
        r = run_batch(p, self.dir)
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse(os.path.exists(marker))
        self.assertIn("json", (r.stderr + r.stdout).lower())

    def test_wrong_shape_json_is_refused(self):
        bad = [
            "[1, 2]",
            "not json at all",
            json.dumps({"comments": [1]}),
            json.dumps({"comments": {"A": "khong phai list"}}),
            json.dumps({"comments": {"A": [{"anchor": 5, "comment": "x"}]}}),
            json.dumps({"comments": {"A": [{"anchor": "x"}]}}),
            json.dumps({"comments": {"A": [{"anchor": "x", "comment": "y", "match": "bad"}]}}),
            json.dumps({"comments": {"A": []}, "files": {"A": "../escape.docx"}}),
        ]
        for i, text in enumerate(bad):
            p = self._write("bad%d.json" % i, text)
            r = run_batch(p, self.dir)
            self.assertNotEqual(r.returncode, 0, text)
            self.assertNotIn("Traceback", r.stderr, text)
        self.assertFalse(os.path.exists(os.path.join(self.dir, "Nguyen Van A Resume_reviewed.docx")))


@unittest.skipUnless(HAS_DOCX, "python-docx not installed")
class BatchReviewPathSafety(unittest.TestCase):
    """RF-S20 / RF-S23: khoa ten mentee khong duoc thoat thu muc; JSON long sau khong traceback."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = self.tmp.name
        self.folder = os.path.join(self.root, "in", "cohort")
        os.makedirs(self.folder)
        for d in (os.path.join(self.root, "victim Resume.docx"),
                  os.path.join(self.folder, "A Resume.docx")):
            doc = docx.Document()
            doc.add_paragraph("Education")
            doc.save(d)

    def _json(self, obj_text):
        p = os.path.join(self.root, "c.json")
        with open(p, "w", encoding="utf-8") as f:
            f.write(obj_text)
        return p

    def _run(self, comments, folder=None):
        return run_batch(self._json(json.dumps(comments)), folder or self.folder)

    def test_traversal_key_refused(self):
        r = self._run({"comments": {"../../victim": [{"anchor": "Education", "comment": "x"}]}})
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.root, "victim Resume_reviewed.docx")))

    def test_absolute_and_odd_keys_refused(self):
        victim = os.path.join(self.root, "victim")
        for key in (victim, "a/b", "a\b", "C:x", "a" + chr(7) + "b", ".."):
            r = self._run({"comments": {key: [{"anchor": "Education", "comment": "x"}]}})
            self.assertEqual(r.returncode, 2, repr(key) + r.stderr)
        self.assertEqual([f for f in os.listdir(self.root) if f.endswith("_reviewed.docx")], [])

    def test_colon_in_files_value_refused(self):
        r = self._run({"comments": {"A": []}, "files": {"A": "cv.docx:stream"}})
        self.assertEqual(r.returncode, 2, r.stderr)

    def test_folder_name_with_docx_output_stays_inside(self):
        odd = os.path.join(self.root, "x.docx_dir")
        os.makedirs(odd)
        shutil.copy(os.path.join(self.folder, "A Resume.docx"), odd)
        r = self._run({"comments": {"A": [{"anchor": "Education", "comment": "x"}]}}, odd)
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertTrue(os.path.exists(os.path.join(odd, "A Resume_reviewed.docx")))
        self.assertEqual(os.listdir(self.root).count("x_reviewed.docx_dir"), 0)

    def test_realpath_containment_helper(self):
        sys.path.insert(0, SCRIPTS)
        self.addCleanup(sys.path.remove, SCRIPTS)
        sys.modules.pop("batch_review", None)
        self.addCleanup(sys.modules.pop, "batch_review", None)
        import batch_review
        self.assertTrue(batch_review.is_inside(self.folder, os.path.join(self.folder, "a.docx")))
        self.assertFalse(batch_review.is_inside(self.folder, os.path.join(self.folder, "..", "victim Resume.docx")))

    def test_deeply_nested_json_is_clean_error(self):
        r = run_batch(self._json("[" * 200000), self.folder)
        self.assertEqual(r.returncode, 2, r.stderr[-300:])
        self.assertNotIn("Traceback", r.stderr)


class NoCodeLoadingInResumeScripts(unittest.TestCase):
    def test_no_exec_eval_runpy_importlib(self):
        for fn in sorted(os.listdir(SCRIPTS)):
            if not fn.endswith(".py"):
                continue
            with open(os.path.join(SCRIPTS, fn), encoding="utf-8") as f:
                tree = ast.parse(f.read())
            for node in ast.walk(tree):
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
                    for n in names:
                        self.assertNotIn(n.split(".")[0], ("runpy", "importlib"), fn)
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                    self.assertNotIn(node.func.id, ("exec", "eval", "compile", "__import__"), fn)
                if isinstance(node, ast.Attribute):
                    self.assertNotEqual(node.attr, "exec_module", fn)


@unittest.skipUnless(HAS_DOCX, "python-docx not installed")
class PdfToDocxSafety(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, SCRIPTS)
        self.addCleanup(sys.path.remove, SCRIPTS)
        sys.modules.pop("pdf_to_docx", None)
        self.addCleanup(sys.modules.pop, "pdf_to_docx", None)
        import pdf_to_docx
        self.m = pdf_to_docx

    def test_control_chars_stripped_check_true_and_abs_path(self):
        seen = {}

        def fake_run(cmd, **kw):
            seen["cmd"], seen["kw"] = cmd, kw
            return subprocess.CompletedProcess(
                cmd, 0, stdout="Ten Ung Vien\n\x00\x07bad\x1bline\nEXPERIENCE\n", stderr="")

        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "o.docx")
            with mock.patch.object(subprocess, "run", fake_run):
                self.m.convert("-evil.pdf", out)
            self.assertTrue(seen["kw"].get("check"))
            self.assertTrue(os.path.isabs(seen["cmd"][-2]), seen["cmd"])
            text = "\n".join(p.text for p in docx.Document(out).paragraphs)
            for ch in ("\x00", "\x07", "\x1b"):
                self.assertNotIn(ch, text)
            self.assertIn("badline", text)


if __name__ == "__main__":
    unittest.main()
