from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from docx import Document
from scripts import course_materials as materials


FIXTURE = Path(__file__).parent / "fixtures" / "LESSON-PLAN.md"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def package_text(path):
    with ZipFile(path) as archive:
        return "\n".join(archive.read(name).decode("utf-8")
                         for name in archive.namelist() if name.endswith(".xml"))


@unittest.skipUnless(shutil.which("officecli"), "OfficeCLI is needed for the Office integration run")
class PublishContract(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.source = self.root / FIXTURE.name
        self.source.write_text(FIXTURE.read_text(encoding="utf-8") + "\n", encoding="utf-8")
        content = self.source.read_text(encoding="utf-8")
        self.source.write_text(content.replace("### S02", "Đáp án: ANSWER_ONLY_101\n\n### S02", 1),
                               encoding="utf-8")
        self.out = self.root / "out"

    def make_template(self, kind, absent=None):
        filename = f"{kind}.docx"
        path = self.root / filename
        document = Document()
        document.sections[0].header.paragraphs[0].text = "Học liệu"
        document.sections[0].footer.paragraphs[0].text = "Tài liệu học viên"
        fields = {key: "{{" + key.upper() + "}}" for key in sorted(materials.TEMPLATE_FIELDS[kind])}
        table = document.add_table(rows=1, cols=2)
        table.rows[0].cells[0].text = "Đối tượng"
        for key, marker in fields.items():
            if key == absent:
                continue
            if key == "title":
                document.add_heading(marker, level=1)
            elif key == "audience":
                table.rows[0].cells[1].text = marker
            else:
                document.add_paragraph(marker)
        document.save(path)
        return {"template": filename, "fields": fields}

    def test_publishes_two_template_types_and_native_learner_slides(self):
        mapping = self.root / "mapping.json"
        kinds = ["syllabus", "lab-guide", "slides"]
        mapping.write_text(json.dumps({kind: self.make_template(kind) for kind in kinds[:2]}), encoding="utf-8")
        original = {path: sha(path) for path in (self.source, mapping, *self.root.glob("*.docx"))}

        paths, errors = materials.publish(self.source, self.out, "learner", kinds, mapping)
        self.assertFalse(errors)
        self.assertEqual(len(paths), 6)
        for target in paths:
            text = package_text(target)
            self.assertIn("DEMO-101", text)
            self.assertNotIn("ANSWER_ONLY_101", text)
            self.assertNotIn("Khuyến khích nhiều cách", text)
            if target.suffix == ".pptx":
                self.assertIn("<p:sp>", text)
                self.assertIn("Mục tiêu", text)
                with ZipFile(target) as archive:
                    self.assertTrue(any(name.startswith("ppt/notesSlides/notesSlide") for name in archive.namelist()))
            if target.name.endswith("-template.docx"):
                self.assertIn("Học liệu", text)
                self.assertIn("Tài liệu học viên", text)
                self.assertIn("<w:tbl>", text)
                self.assertIn("Đối tượng", text)
                self.assertIn("người mới bắt đầu", text)
                self.assertNotIn("{{TITLE}}", text)
        self.assertEqual({path: sha(path) for path in original}, original)
        snapshots = {path: sha(path) for path in paths}
        with self.assertRaises(FileExistsError):
            materials.publish(self.source, self.out, "learner", kinds, mapping)
        self.assertEqual({path: sha(path) for path in paths}, snapshots)

    def test_mapping_error_keeps_neutral_and_original_bytes(self):
        mapping = self.root / "mapping.json"
        entry = self.make_template("syllabus", absent="assessment")
        mapping.write_text(json.dumps({"syllabus": entry}), encoding="utf-8")
        path = self.root / entry["template"]
        original = sha(path), sha(self.source)
        paths, errors = materials.publish(self.source, self.out, "learner", ["syllabus"], mapping)
        self.assertEqual(len(paths), 1)
        self.assertTrue(paths[0].is_file())
        self.assertIn("assessment", errors[0])
        self.assertIn("ASSESSMENT", errors[0])
        self.assertEqual((sha(path), sha(self.source)), original)

    def test_instructor_notes_are_in_word_and_speaker_notes(self):
        paths, errors = materials.publish(self.source, self.out, "instructor", ["lesson-plan", "slides"])
        self.assertFalse(errors)
        word = next(path for path in paths if path.suffix == ".docx")
        slide = next(path for path in paths if path.name.endswith("-S01.pptx"))
        self.assertIn("ANSWER_ONLY_101", package_text(word))
        paragraphs = Document(word).paragraphs
        pairs = [(previous, following) for previous, following in zip(paragraphs, paragraphs[1:])
                 if following.text.startswith(("Minh chứng: ", "Kiểm hiểu: "))]
        self.assertTrue(pairs)
        self.assertTrue(all(previous.paragraph_format.keep_with_next for previous, _ in pairs))
        self.assertTrue(all(p.paragraph_format.keep_with_next for p in paragraphs if p.style.name == "Heading 1"))
        with ZipFile(slide) as archive:
            self.assertIn(b"ANSWER_ONLY_101", archive.read("ppt/notesSlides/notesSlide1.xml"))
            self.assertNotIn(b"ANSWER_ONLY_101", archive.read("ppt/slides/slide1.xml"))

    def test_failed_office_run_does_not_create_final_artifacts(self):
        before = sha(self.source)
        with patch.object(materials, "office_validate", side_effect=ValueError("validation failed")):
            with self.assertRaisesRegex(ValueError, "validation failed"):
                materials.publish(self.source, self.out, "learner", ["syllabus"])
        self.assertEqual(list(self.out.iterdir()), [])
        self.assertEqual(sha(self.source), before)


    def test_learner_template_cannot_pass_through_unmapped_content(self):
        entry = self.make_template("syllabus")
        path = self.root / entry["template"]
        mapping = self.root / "mapping.json"
        mapping.write_text(json.dumps({"syllabus": entry}), encoding="utf-8")
        document = Document(path)
        document.core_properties.comments = "INTERNAL_PROPERTY_101"
        document.styles["Normal"].name = "INTERNAL_STYLE_101"
        document.save(path)
        outputs, failures = materials.publish(self.source, self.out, "learner", ["syllabus"], mapping)
        self.assertFalse(failures)
        for target in outputs:
            self.assertNotIn("INTERNAL_PROPERTY_101", package_text(target))
            self.assertNotIn("INTERNAL_STYLE_101", package_text(target))

        document = Document(path)
        document.sections[0].header.paragraphs[0].text = "INTERNAL_HEADER_101"
        document.save(path)
        outputs, failures = materials.publish(self.source, self.out / "unsafe", "learner", ["syllabus"], mapping)
        self.assertEqual(len(outputs), 1)
        self.assertIn("Mẫu học viên", failures[0])
        self.assertNotIn("INTERNAL_HEADER_101", package_text(outputs[0]))

    def test_mid_publish_failure_rolls_back_only_this_invocations_outputs(self):
        self.out.mkdir()
        other = self.out / "other.docx"
        other.write_bytes(b"previous output")
        publish_new = materials.publish_new

        def fail_second(staged, destination):
            if destination.name.endswith("-lesson-plan.docx"):
                destination.write_bytes(b"concurrent output")
                raise FileExistsError(destination)
            publish_new(staged, destination)

        with patch.object(materials, "publish_new", side_effect=fail_second):
            with self.assertRaises(FileExistsError):
                materials.publish(self.source, self.out, "learner", ["syllabus", "lesson-plan"])
        self.assertEqual(other.read_bytes(), b"previous output")
        self.assertEqual(len(list(self.out.iterdir())), 2)
        self.assertEqual(next(self.out.glob("*lesson-plan.docx")).read_bytes(), b"concurrent output")


if __name__ == "__main__":
    unittest.main()
