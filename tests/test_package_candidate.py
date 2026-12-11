import io
from pathlib import Path
import sys
import unittest
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from package_candidate import checked_asset, checked_source, lookup_digest, verify_inventory


def zipped(files):
    blob = io.BytesIO()
    with ZipFile(blob, "w") as archive:
        for path, data in files.items():
            archive.writestr(path, data)
    return blob.getvalue()


class CandidateChecksTest(unittest.TestCase):
    def test_rejects_branch_history_markers_and_data_locations(self):
        clean = zipped({"README.md": "Neutral guide", "skills/demo/SKILL.md": "demo"})
        self.assertEqual(len(checked_source(clean, ())), 2)
        for path, body in (("README.md", "S" + "PR-999 internal work"),
                           ("workspaces/course/notes.txt", "demo"),
                           ("skills/demo/example.docx", "demo"),
                           ("README.md", "fixture-" + "private-client")):
            with self.subTest(path=path):
                with self.assertRaises(ValueError):
                    checked_source(zipped({path: body}), ("fixture-private-client",))

    def test_reads_office_notes_and_xml_as_text(self):
        good = zipped({"[Content_Types].xml": "<Types/>", "ppt/slides/slide1.xml": "<doc>Course</doc>"})
        checked_asset("lesson.pptx", good, ())
        leak = zipped({"[Content_Types].xml": "<Types/>",
                       "ppt/notesSlides/notesSlide1.xml": "<doc>train<run/>ing alias</doc>"})
        with self.assertRaises(ValueError):
            checked_asset("lesson.pptx", leak, ("training alias",))

    def test_digests_are_reproducible(self):
        self.assertEqual(lookup_digest("doc.txt", b"ok")["length"], 2)
        self.assertEqual(len(lookup_digest("doc.txt", b"ok")["sha256"]), 64)

    def test_inventory_checks_paths_and_bytes(self):
        content = {"README.md": b"guide"}
        inventory = [lookup_digest("README.md", b"guide") | {"kind": "docs", "license": "MIT"}]
        self.assertEqual(verify_inventory(content, inventory)[0]["scan_status"], "passed")
        with self.assertRaisesRegex(ValueError, "different paths"):
            verify_inventory(content | {"another.txt": b"unreviewed"}, inventory)
        with self.assertRaisesRegex(ValueError, "bytes differ"):
            verify_inventory({"README.md": b"changed"}, inventory)

    def test_office_thumbnail_requires_removal(self):
        thumbnail = zipped({"[Content_Types].xml": "<Types/>", "docProps/thumbnail.jpeg": b"preview"})
        with self.assertRaisesRegex(ValueError, "unclassified binary"):
            checked_asset("lesson.docx", thumbnail, ())
