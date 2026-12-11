import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "academy_paths.py"


class AcademyPathsTest(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name).resolve()
        self.env = os.environ.copy()
        for key in ("WS_AGENT_ACADEMY_TEAM", "ACADEMY_WORK", "OPCOS_ROOT",
                    "OPCOS_WORKSPACES", "ACADEMY_SAVE_LEARNERS"):
            self.env.pop(key, None)

    def run_path(self, role, *args, **env):
        return subprocess.run(
            [sys.executable, "-B", str(SCRIPT), role, *args],
            env=self.env | env, text=True, capture_output=True, check=False,
        )

    def write_map(self, paths):
        body = json.dumps({"schema_version": 1, "paths": paths})
        (self.root / "README.md").write_text(
            "Ignore this unstructured example: placeholder only.\n<!-- academy-workspace -->\n```json\n" + body + "\n```\n",
            encoding="utf-8",
        )

    def test_custom_readme_takes_precedence_and_writes_nothing(self):
        self.write_map({"curriculum": "Courses/Design", "materials": "Courses/Delivery"})
        result = self.run_path("materials", "--workspace", str(self.root))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(Path(result.stdout.strip()), self.root / "Courses" / "Delivery")
        self.assertFalse((self.root / "Courses").exists())

    def test_bad_paths_are_rejected(self):
        for value in ("../escape", "C:/elsewhere", "/elsewhere", "course:stream", "_PRIVATE/results"):
            with self.subTest(value=value):
                self.write_map({"grading": value})
                result = self.run_path("grading", "--workspace", str(self.root))
                self.assertEqual(result.returncode, 2)
                self.assertIn("academy workspace:", result.stderr)

    def test_legacy_and_managed_roots(self):
        legacy = self.run_path("grading", ACADEMY_WORK=str(self.root))
        self.assertEqual(Path(legacy.stdout.strip()), self.root)
        station = self.run_path("materials", OPCOS_WORKSPACES=str(self.root))
        self.assertEqual(Path(station.stdout.strip()), self.root / "10_ACADEMY" / "03_COURSE_MATERIALS")

    def test_relocated_opcos_resolves_current_area_and_workspace_readme(self):
        previous = self.root / "before"
        workspace = previous / "stations" / "Learning Team"
        workspace.mkdir(parents=True)
        layout = {"areas": [{"id": "academy_workspace", "rel_path": "stations/Learning Team"}]}
        (previous / "paths.json").write_text(json.dumps(layout), encoding="utf-8")
        original = self.root
        self.root = workspace
        self.write_map({"materials": "Courses/Delivery", "grading": "Review/Projects"})
        self.root = original
        current = self.root / "after"
        previous.rename(current)
        result = self.run_path("materials", OPCOS_ROOT=str(current), OPCOS_WORKSPACES=str(previous))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(Path(result.stdout.strip()), current / "stations" / "Learning Team" / "Courses" / "Delivery")
        self.assertFalse(previous.exists())

    def test_learner_storage_is_opt_in(self):
        args = ("--workspace", str(self.root))
        denied = self.run_path("learners", *args)
        allowed = self.run_path("learners", *args, "--allow-learner-storage")
        self.assertEqual(denied.returncode, 2)
        self.assertEqual(allowed.returncode, 0, allowed.stderr)
        self.assertFalse((self.root / "06_LEARNER_EVALUATION").exists())

    def test_ambiguous_folders_are_not_selected(self):
        (self.root / "02_CURRICULUM").mkdir()
        (self.root / "Curriculum").mkdir()
        result = self.run_path("curriculum", "--workspace", str(self.root))
        self.assertEqual(result.returncode, 2)
        self.assertIn("ambiguous", result.stderr)
