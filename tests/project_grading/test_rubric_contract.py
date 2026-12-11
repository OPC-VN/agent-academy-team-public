from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile


SCRIPTS = Path(__file__).resolve().parents[2] / "skills" / "project-grading" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import scoring


def make_review(artifact_type="report"):
    scores = {
        criterion: {"score": points, "comment": "Observed the required work."}
        for criterion, points in zip(scoring.DEFAULT_MAX, (20, 20, 16, 12, 12))
    }
    return {
        "schema": "project-review/1",
        "project_name": "Synthetic project",
        "rubric_version": "general/1",
        "confirmed": False,
        "total_score": 80,
        "scores": scores,
        "evidence": [
            {
                "artifact_type": artifact_type, "criterion_id": criterion,
                "observation": "Observed the required work.", "evidence_ref": f"Artifact section {criterion}",
                "limitations": "",
            }
            for criterion in scores
        ],
        "strengths": [{"title": "Clear method", "detail": "The method can be repeated."}],
        "weaknesses": [{"title": "Scope", "detail": "Add one boundary case."}],
        "improvements": [{"title": "Test a boundary case", "detail": "Record a counterexample."}],
    }


class RubricContract(unittest.TestCase):
    def test_two_tools_and_power_bi_evidence_use_the_same_scores(self):
        for artifact_type in ("report", "spreadsheet", "power-bi"):
            with self.subTest(artifact_type=artifact_type):
                evaluation, needs_review = scoring.evaluate(make_review(artifact_type))
                self.assertEqual(evaluation["total_score"], 80)
                self.assertEqual(evaluation["total_max"], 100)
                self.assertEqual(needs_review, ())
                self.assertEqual(sum(item["score"] for item in evaluation["scores"].values()), 80)

    def test_teacher_rubric_and_threshold(self):
        review = make_review()
        review.update(rubric_version="teacher/2", pass_score=8, total_score=7)
        review["rubric"] = [{"id": "method", "label": "Method", "max": 10}]
        review["scores"] = {"method": {"score": 7, "comment": "Check the assumptions."}}
        review["evidence"] = [{"artifact_type": "analysis", "criterion_id": "method",
                               "observation": "Contains a testable model.", "evidence_ref": "Section 1"}]
        evaluation, needs_review = scoring.evaluate(review)
        self.assertEqual(evaluation["total_max"], 10)
        self.assertEqual(evaluation["pass_score"], 8)
        self.assertEqual(needs_review, ())

    def test_bad_score_bad_total_and_missing_evidence(self):
        review = make_review()
        review["scores"]["technical"]["score"] = 26
        with self.assertRaisesRegex(ValueError, "technical"):
            scoring.evaluate(review)
        review["scores"]["technical"]["score"] = 21
        with self.assertRaisesRegex(ValueError, "total_score"):
            scoring.evaluate(review)
        review["scores"]["technical"]["score"] = 20
        review["evidence"] = [e for e in review["evidence"] if e["criterion_id"] != "technical"]
        evaluation, needs_review = scoring.evaluate(review)
        self.assertIn("technical", needs_review)
        self.assertIsNone(evaluation["scores"]["technical"]["score"])
        self.assertIsNone(evaluation["total_score"])

    def test_export_gate_requires_approval_and_evidence(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)
            source = path / "draft.json"
            target = path / "reports" / "project.docx"
            command = [sys.executable, "-B", str(SCRIPTS / "build_evaluation_docx.py"),
                       "--input", str(source), "--output", str(target)]
            review = make_review("spreadsheet")
            for confirmed, count, expected in ((False, 5, 2), (True, 4, 2), (True, 5, 0)):
                with self.subTest(confirmed=confirmed, count=count):
                    review["confirmed"] = confirmed
                    updated = dict(review, evidence=review["evidence"][:count])
                    source.write_text(json.dumps(updated), encoding="utf-8")
                    env = {key: value for key, value in os.environ.items() if key not in (
                        "WS_AGENT_ACADEMY_TEAM", "ACADEMY_WORK", "OPCOS_ROOT", "OPCOS_WORKSPACES",
                    )}
                    result = subprocess.run(command, capture_output=True, env=env, check=False)
                    self.assertEqual(result.returncode, expected, result.stderr)
                    self.assertEqual(target.is_file(), expected == 0)
            with ZipFile(target) as archive:
                text = archive.read("word/document.xml").decode("utf-8")
                self.assertIn("80/100", text)
                self.assertIn("general/1", text)
                self.assertIn("Artifact section technical", text)
                self.assertIn("Test a boundary case", text)
                self.assertIn("Record a counterexample.", text)

    def test_legacy_review_requires_each_confirmation_and_preserves_weights(self):
        legacy = {
            "schema": "review/1", "student": "Learner A",
            "project_type": "Sample", "confirmed": True,
            "items": [{"id": "comment", "kind": "overview_en", "value": "Verified.", "confirmed": False}],
            "scores": {key: {"score": 5, "max": points, "confirmed": True}
                       for key, points in zip(scoring.DEFAULT_MAX, (25, 30, 20, 20, 5))},
        }
        with self.assertRaises(scoring.ReviewNotConfirmed):
            scoring.load_confirmed(legacy)
        legacy["items"][0]["confirmed"] = True
        evaluation = scoring.load_confirmed(legacy)
        self.assertEqual(evaluation["scores"]["technical"]["max"], 30)
        self.assertEqual(evaluation["overview_en"], "Verified.")
        self.assertEqual(evaluation["total_score"], 25)
        legacy["scores"]["extra"] = {"score": 5, "confirmed": True}
        with self.assertRaises(ValueError):
            scoring.load_confirmed(legacy)


    def test_reserved_rubric_rejects_custom_criteria_in_check_and_export(self):
        review = make_review()
        review["confirmed"] = True
        review["rubric"] = [{"id": "requirement", "label": "Changed label", "max": 100}]
        with TemporaryDirectory() as folder:
            base = Path(folder)
            source = base / "draft.json"
            report = base / "report.docx"
            source.write_text(json.dumps(review), encoding="utf-8")
            command = [sys.executable, "-B", str(SCRIPTS / "build_evaluation_docx.py"), "--input", str(source)]
            for args in (["--check"], ["--workspace", str(base), "--output", "report.docx"]):
                result = subprocess.run([*command, *args], capture_output=True, check=False)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn(b"general/1", result.stderr)
            self.assertFalse(report.exists())

    def test_selected_grading_workspace_bounds_relative_and_absolute_paths(self):
        review = make_review()
        review["confirmed"] = True
        with TemporaryDirectory() as folder:
            base = Path(folder)
            workspace = base / "selected"
            workspace.mkdir()
            (workspace / "README.md").write_text(
                '<!-- academy-workspace -->\n' + chr(96) * 3 + 'json\n'
                '{"schema_version":1,"paths":{"grading":"Results"}}\n' + chr(96) * 3 + '\n', encoding="utf-8")
            source = base / "draft.json"
            source.write_text(json.dumps(review), encoding="utf-8")
            command = [sys.executable, "-B", str(SCRIPTS / "build_evaluation_docx.py"), "--input", str(source),
                       "--workspace", str(workspace), "--output"]
            refused = base / "outside.docx"
            result = subprocess.run([*command, str(refused)], capture_output=True, check=False)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertFalse(refused.exists())
            result = subprocess.run([*command, "reports/graded.docx"], capture_output=True, check=False)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((workspace / "Results/reports/graded.docx").is_file())

    def test_managed_grading_uses_relocated_root_without_workspace_override(self):
        review = make_review()
        review["confirmed"] = True
        with TemporaryDirectory() as folder:
            base = Path(folder)
            runtime = base / "new root"
            workspace = runtime / "stations/Training"
            workspace.mkdir(parents=True)
            (runtime / "paths.json").write_text(json.dumps(
                {"areas": [{"id": "academy_workspace", "rel_path": "stations/Training"}]}
            ), encoding="utf-8")
            source = base / "draft.json"
            source.write_text(json.dumps(review), encoding="utf-8")
            env = {key: value for key, value in os.environ.items() if key not in (
                "WS_AGENT_ACADEMY_TEAM", "ACADEMY_WORK", "OPCOS_WORKSPACES",
            )}
            env["OPCOS_ROOT"] = str(runtime)
            result = subprocess.run(
                [sys.executable, "-B", str(SCRIPTS / "build_evaluation_docx.py"),
                 "--input", str(source), "--output", "managed.docx"],
                cwd=base, env=env, capture_output=True, check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((workspace / "06_LEARNER_EVALUATION/grading/managed.docx").is_file())
            self.assertFalse((base / "managed.docx").exists())


if __name__ == "__main__":
    unittest.main()
