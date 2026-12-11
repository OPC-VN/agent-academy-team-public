from __future__ import annotations

import csv
import json
import os
from datetime import date
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from openpyxl import Workbook, load_workbook

from scripts import curriculum_workbook as curriculum


HEADERS = {
    "CHAPTER": "Chapter_ID Chapter_Name Part/Section Duration_Min Bloom_Level Learning_Objectives Key_Concepts Main_Content Activities Exercises Supporting_Blog Supporting_Video Dataset_File Tools_Required Notes",
    "BLOG": "Blog_ID Related_Chapter Blog_Title Blog_Type Summary Target_Reader Estimated_ReadTime Word_Count Outline_H2 Key_Points Writing_Prompt Call_To_Action Platform Status URL",
    "VIDEO": "Video_ID Related_Chapter Video_Title Video_Type Duration_Min Presenter_Style Content_Summary Script_Outline Key_Sections Visual_Notes Software_Tools Dataset_Used Production_Notes Status Video_URL",
    "CAPSTONE": "Capstone_ID Project_Name Business_Context Objective Duration_Hours Submission_Format Dataset_Description Dataset_Schema Dataset_File Required_Tasks Bonus_Tasks Rubric_Functionality Rubric_Design Rubric_Accuracy Rubric_Innovation Pass_Score Max_Score Deadline Sample_Output",
    "QUIZ": "Quiz_ID Related_Chapter Quiz_Type Bloom_Level Difficulty Question Option_A Option_B Option_C Option_D Correct_Answer Explanation Ordering_Items Matching_Left Matching_Right Fill_Answer Time_Limit_Sec Tags",
}
ROWS = {
    "CHAPTER": ["CH01", "Lập kế hoạch", None, 60, "L3", "Sắp xếp công việc", "Ưu tiên", "Thời gian", "Demo",
                "Bài tập", "BL01", "VD01", None, "Bút", "Giảng viên"],
    "BLOG": ["BL01", "CH01", "Dự phòng", "Pre-reading", "Tóm tắt", "Người mới", 5, None, "Bối cảnh;Bước làm",
             "Mốc giờ", "Viết tình huống", "Làm thử", "Workspace", "Draft", None],
    "VIDEO": ["VD01", "CH01", "Sắp xếp lịch", "Demo", 6, "Lời dẫn", "Tóm tắt", "Đầu buổi", "Intro;Demo",
              None, "Bảng lịch", None, None, "Script", None],
    "CAPSTONE": ["CP01", "Hồ sơ tuần", "Bối cảnh giả", "Giải thích lựa chọn", 2.5, "PDF", "Dữ liệu giả",
                 "Mã việc, phút", "issues.csv", "Tính thời gian", None,
                 "Đúng yêu cầu", "Rõ ràng", "Kết quả đúng", "Có giải pháp", 10, 16, None, None],
    "QUIZ": ["QZ001", "CH01", "MC", "L3", "Medium", "Bạn chọn việc nào, vì sao?\nGiải thích.",
             "Việc A", None, "Việc C", None, "A;C", 'Giải thích "thời gian".', None, None, None, None, 45,
             "lịch;dự phòng"],
}


class LegacyWorkbook(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.source = self.root / "curriculum.xlsx"
        self.output = self.root / "deliverables" / "quiz.csv"

    def save_sample(self, *, flashcards=True, edit=None):
        workbook = Workbook()
        workbook.active.title = "README"
        workbook.active["A1"] = "Synthetic training course"
        for name, header in HEADERS.items():
            sheet = workbook.create_sheet(name)
            sheet.append(header.split())
            sheet.append(ROWS[name])
        for footer in ("Tổng câu hỏi", "SC count", "SC %", "MC count", "MC %", "TF count", "TF %",
                       "Ordering", "Matching", "Fill"):
            workbook["QUIZ"].append([f"{footer}:", "=COUNTA(A:A)-1"])
        stats = workbook.create_sheet("QUIZ_STATS")
        stats.append(["Metric", "Count", "Percentage", "Target", "Status"])
        stats.append(["Total Questions", "=COUNTA(QUIZ!A:A)-2", "100%", ">=20", "Draft"])
        if flashcards:
            cards = workbook.create_sheet("FLASHCARD")
            cards.append(["Card_ID", "Front", "Back", "Concept", "Source", "Difficulty", "Next_Review"])
            cards.append(["FC001", "Để làm gì?", "Chừa thời gian dự phòng", "Lịch", None, "Easy", date(2026, 12, 11)])
        if edit:
            edit(workbook)
        workbook.save(self.source)
        workbook.close()

    def test_eight_sheet_workbook_and_quiz_csv_preserve_source(self):
        self.save_sample()
        before = self.source.read_bytes()
        tables = curriculum.read_curriculum(self.source)
        self.assertEqual(tables["BLOG"][0]["Related_Chapter"], "CH01")
        self.assertEqual(tables["CAPSTONE"][0]["Max_Score"], 16)
        self.assertEqual(tables["FLASHCARD"][0]["Card_ID"], "FC001")
        curriculum.export_quiz(tables, self.output)
        with self.output.open(encoding="utf-8-sig", newline="") as csv_file:
            reader = csv.DictReader(csv_file)
            rows = list(reader)
        self.assertEqual(len(reader.fieldnames), 18)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["Question"], "Bạn chọn việc nào, vì sao?\nGiải thích.")
        self.assertEqual(rows[0]["Related_Chapter"], "CH01")
        self.assertEqual(rows[0]["Correct_Answer"], "A;C")
        self.assertEqual(rows[0]["Option_B"], "")
        self.assertEqual(rows[0]["Time_Limit_Sec"], "45")
        self.assertEqual(self.source.read_bytes(), before)
        workbook = load_workbook(self.source, read_only=True)
        self.addCleanup(workbook.close)
        self.assertEqual(workbook["QUIZ_STATS"]["B2"].value, "=COUNTA(QUIZ!A:A)-2")

    def test_seven_sheet_workbook_validates(self):
        self.save_sample(flashcards=False)
        self.assertNotIn("FLASHCARD", curriculum.read_curriculum(self.source))

    def test_schema_and_relationship_errors_warn_before_writing(self):
        edits = (
            (lambda wb: wb.remove(wb["QUIZ_STATS"]), "QUIZ_STATS"),
            (lambda wb: setattr(wb["QUIZ"]["L1"], "value", "Other"), "Explanation"),
            (lambda wb: setattr(wb["QUIZ"]["L2"], "value", None), "Explanation"),
            (lambda wb: wb["BLOG"].append([cell.value for cell in wb["BLOG"][2]]), "BL01"),
            (lambda wb: setattr(wb["VIDEO"]["B2"], "value", "CH99"), "CH99"),
            (lambda wb: setattr(wb["CHAPTER"]["K2"], "value", "BL99"), "BL99"),
            (lambda wb: setattr(wb["CAPSTONE"]["P2"], "value", 30), "Pass_Score"),
        )
        for edit, expected in edits:
            with self.subTest(expected=expected):
                self.save_sample(edit=edit)
                before = self.source.read_bytes()
                with self.assertRaisesRegex(ValueError, expected):
                    curriculum.read_curriculum(self.source)
                self.assertEqual(self.source.read_bytes(), before)
                self.assertFalse(self.output.parent.exists())

    def test_formula_like_quiz_text_is_rejected_and_existing_csv_is_preserved(self):
        def literal_formula(workbook):
            cell = workbook["QUIZ"]["F2"]
            cell.value = "=1+1"
            cell.data_type = "s"

        self.save_sample(edit=literal_formula)
        with self.assertRaisesRegex(ValueError, "Question"):
            curriculum.export_quiz(curriculum.read_curriculum(self.source), self.output)
        self.assertFalse(self.output.parent.exists())
        self.save_sample()
        self.output.parent.mkdir()
        self.output.write_bytes(b"Existing export")
        before = self.source.read_bytes()
        with self.assertRaises(FileExistsError):
            curriculum.export_quiz(curriculum.read_curriculum(self.source), self.output)
        self.assertEqual(self.source.read_bytes(), before)
        self.assertEqual(self.output.read_bytes(), b"Existing export")


    def test_cli_writes_to_workspace_assessments_and_rejects_other_paths(self):
        self.save_sample()
        workspace = self.root / "course"
        workspace.mkdir()
        (workspace / "README.md").write_text(
            "<!-- academy-workspace -->\n" + chr(96) * 3 + "json\n"
            '{"schema_version": 1, "paths": {"assessments": "Assessments"}}\n'
            + chr(96) * 3 + "\n", encoding="utf-8",
        )
        tool = Path(curriculum.__file__)
        command = [sys.executable, "-B", str(tool), "export-quiz", str(self.source),
                   "--workspace", str(workspace), "--output"]
        out = self.root / "outside.csv"
        refused = subprocess.run([*command, str(out)], capture_output=True, check=False)
        self.assertEqual(refused.returncode, 1, refused.stderr)
        self.assertFalse(out.exists())
        exported = subprocess.run([*command, "quiz.csv"], capture_output=True, check=False)
        self.assertEqual(exported.returncode, 0, exported.stderr)
        self.assertTrue((workspace / "Assessments" / "quiz.csv").is_file())


    def test_current_and_legacy_opcos_environment_use_assessments_role(self):
        (self.root / "paths.json").write_text(
            json.dumps({"areas": [{"id": "academy_workspace", "rel_path": "managed/current"}]}), encoding="utf-8",
        )
        cases = (
            ({"OPCOS_ROOT": str(self.root), "OPCOS_WORKSPACES": str(self.root / "legacy")},
             self.root / "managed/current"),
            ({"OPCOS_WORKSPACES": str(self.root / "legacy")}, self.root / "legacy/10_ACADEMY"),
        )
        for environ, workspace in cases:
            with self.subTest(environ=environ), patch.dict(os.environ, environ, clear=True):
                self.assertEqual(curriculum.output_path(Path("quiz.csv"), None),
                                 (workspace / "04_ASSESSMENTS" / "quiz.csv").resolve())
                with self.assertRaisesRegex(ValueError, "assessments"):
                    curriculum.output_path(self.root / "outside.csv", None)


    def test_each_quiz_type_uses_its_authored_legacy_fields(self):
        def set_quiz(workbook, kind, answer, fields):
            quiz = workbook["QUIZ"]
            quiz["C2"] = kind
            quiz["K2"] = answer
            for cell, value in fields.items():
                quiz[cell] = value

        accepted = (
            ("SC", "A", {}), ("MC", "A;C", {}), ("TF", "Đúng", {}),
            ("Ordering", "Bước A;Bước B", {"M2": "Bước B;Bước A"}),
            ("Matching", "A–1;B–2", {"N2": "A;B", "O2": "1;2"}),
            ("Fill", "Nội dung", {"P2": "Nội dung"}),
        )
        for kind, answer, fields in accepted:
            with self.subTest(kind=kind):
                self.save_sample(edit=lambda wb: set_quiz(wb, kind, answer, fields))
                self.assertEqual(curriculum.read_curriculum(self.source)["QUIZ"][0]["Correct_Answer"], answer)

        rejected = (
            ("SC", "B", {}, "Correct_Answer"), ("SC", "A;C", {}, "Correct_Answer"),
            ("MC", "A;B", {}, "Correct_Answer"), ("MC", "A;A", {}, "Correct_Answer"),
            ("MC", 11, {}, "Correct_Answer"), ("TF", "Maybe", {}, "Correct_Answer"),
            ("Ordering", "A;B", {}, "Ordering_Items"),
            ("Matching", "A–1;B–2", {"N2": "A;B", "O2": "1;2;3"}, "Matching_Right"),
            ("Fill", "Nội dung", {}, "Fill_Answer"),
        )
        for kind, answer, fields, message in rejected:
            with self.subTest(kind=kind, answer=answer):
                self.save_sample(edit=lambda wb: set_quiz(wb, kind, answer, fields))
                with self.assertRaisesRegex(ValueError, message):
                    curriculum.read_curriculum(self.source)


    def test_skill_only_layout_runs_all_authoring_entry_points(self):
        self.save_sample()
        checkout = Path(__file__).resolve().parents[2]
        cache = self.root / "native" / "skills"
        for name in ("course-design", "project-grading"):
            shutil.copytree(checkout / "skills" / name, cache / name)

        course_cli = cache / "course-design" / "scripts"
        grading = cache / "project-grading"
        workspace = self.root / "workspace"
        workspace.mkdir()
        roles = {"materials": "03_COURSE_MATERIALS", "assessments": "04_ASSESSMENTS",
                 "grading": "06_LEARNER_EVALUATION/grading"}
        (workspace / "README.md").write_text(
            "<!-- academy-workspace -->\n" + chr(96) * 3 + "json\n"
            + json.dumps({"schema_version": 1, "paths": roles}) + "\n" + chr(96) * 3 + "\n",
            encoding="utf-8",
        )
        lesson = workspace / "LESSON-PLAN.md"
        shutil.copyfile(Path(__file__).parent / "fixtures" / lesson.name, lesson)
        review = json.loads((grading / "assets/project-review.example.json").read_text(encoding="utf-8"))
        review["confirmed"] = True
        review_file = workspace / "review.json"
        review_file.write_text(json.dumps(review), encoding="utf-8")
        commands = (
            (course_cli / "academy_paths.py", "materials", "--workspace", workspace),
            (course_cli / "course_materials.py", "validate", lesson),
            (course_cli / "curriculum_workbook.py", "export-quiz", self.source, "--workspace", workspace, "--output",
             "quiz.csv"),
            (grading / "scripts/build_evaluation_docx.py", "--input", review_file, "--workspace", workspace, "--output",
             "graded.docx"),
        )
        for script, *arguments in commands:
            with self.subTest(script=script.name):
                result = subprocess.run([sys.executable, "-B", str(script), *map(str, arguments)],
                                        cwd=self.root, capture_output=True, check=False)
                self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((workspace / "04_ASSESSMENTS/quiz.csv").is_file())
        self.assertTrue((workspace / "06_LEARNER_EVALUATION/grading/graded.docx").is_file())


if __name__ == "__main__":
    unittest.main()
