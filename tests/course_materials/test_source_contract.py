from __future__ import annotations

import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts import course_materials as materials


FIXTURE = Path(__file__).parent / "fixtures" / "LESSON-PLAN.md"


class SourceContract(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.source = self.root / "LESSON-PLAN.md"
        self.source.write_bytes(FIXTURE.read_bytes())

    def test_course_and_session_minutes(self):
        plan = materials.load_plan(self.root)
        self.assertEqual(plan.minutes, 120)
        self.assertEqual([session.minutes for session in plan.sessions], [60, 60])

    def test_bad_minutes_and_unknown_objective(self):
        original = self.source.read_text(encoding="utf-8")
        for old, new, expected in [
            ("| 35 |", "| 30 |", "S01"),
            ("| LO01 | Câu trả lời ngắn", "| LO99 | Câu trả lời ngắn", "LO99"),
            ("## Học liệu dẫn xuất", "## Mục khác", "Học liệu dẫn xuất"),
            ("| LO02 | Lập", "| LO01 | Lập", "LO01"),
        ]:
            with self.subTest(old=old):
                self.source.write_text(original.replace(old, new, 1), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, expected):
                    materials.load_plan(self.root)

    def test_alias_with_bom_and_newlines_then_conflicting_alias(self):
        alternate = self.root / "LESSON_PLAN.md"
        alternate.write_bytes(b"\xef\xbb\xbf" + self.source.read_bytes().replace(b"\r\n", b"\n"))
        self.assertEqual(materials.find_source(self.root), self.source)
        alternate.write_bytes(b"Different")
        with self.assertRaisesRegex(ValueError, "LESSON-PLAN.md.*LESSON_PLAN.md"):
            materials.find_source(self.root)
        self.assertEqual(materials.find_source(self.source), self.source)

    def test_all_legacy_names_read_only_and_draft(self):
        self.source.unlink()
        for name in ("LESSON_PLAN.md", "SYLLABUS.md", "DEMO-101_SYLLABUS.md"):
            with self.subTest(name=name):
                legacy = self.root / name
                legacy.write_bytes(b"# Example syllabus\r\n\r\nReview this content.")
                before = hashlib.sha256(legacy.read_bytes()).digest()
                draft = self.root / "out" / "LESSON-PLAN.md"
                materials.import_legacy(self.root, draft)
                self.assertIn("status: draft", draft.read_text(encoding="utf-8"))
                self.assertIn("# Example syllabus", draft.read_text(encoding="utf-8"))
                self.assertEqual(hashlib.sha256(legacy.read_bytes()).digest(), before)
                with self.assertRaises(FileExistsError):
                    materials.import_legacy(self.root, draft)
                legacy.unlink()
                draft.unlink()

    def test_draft_is_not_publishable(self):
        original = self.source.read_text(encoding="utf-8")
        self.source.write_text(original.replace("status: approved", "status: draft"), encoding="utf-8")
        out = self.root / "out"
        with self.assertRaisesRegex(ValueError, "approved"):
            materials.publish(self.source, out, "learner", ["syllabus"])
        self.assertFalse(out.exists())


    def test_import_cannot_publish_by_flipping_status(self):
        old = self.root / "SYLLABUS.md"
        old.write_text("Historic course", encoding="utf-8")
        imported = self.root / "review" / "LESSON-PLAN.md"
        materials.import_legacy(old, imported)
        haystack = imported.read_text(encoding="utf-8").replace("status: draft", "status: approved")
        imported.write_text(haystack, encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "import_review"):
            materials.load_plan(imported)
        imported.write_text(haystack.replace("import_review: pending\n", ""), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Tên khóa"):
            materials.load_plan(imported)


if __name__ == "__main__":
    unittest.main()
