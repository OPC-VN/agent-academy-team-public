"""Kiểm schema hồ sơ người học và ví dụ tổng hợp trong repo.

Gói cần cài: `pyyaml`, `jsonschema`. Thiếu một trong hai thì test bị bỏ qua kèm tên gói.
"""
import copy
import json
import unittest
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None
try:
    import jsonschema
except ImportError:  # pragma: no cover
    jsonschema = None

ROOT = Path(__file__).resolve().parents[2]
CLASSROOM = ROOT / "classroom"
SCHEMA_PATH = CLASSROOM / "learner-profile.schema.json"
EXAMPLE_PATH = CLASSROOM / "examples" / "learner-profile.example.yaml"
ROLES_PATH = CLASSROOM / "roles.yaml"
SKIP_DIRS = {".git", "__pycache__", "out", ".tmp"}


def unlabeled_profiles(data):
    """Số chỗ có khoá `learner_id` ở mọi mức lồng mà bản chứa nó không có `example: true`."""
    count = 0
    if isinstance(data, dict):
        if "learner_id" in data and data.get("example") is not True:
            count += 1
        for value in data.values():
            count += unlabeled_profiles(value)
    elif isinstance(data, list):
        for value in data:
            count += unlabeled_profiles(value)
    return count


def has_learner_id(data):
    if isinstance(data, dict):
        return "learner_id" in data or any(has_learner_id(v) for v in data.values())
    if isinstance(data, list):
        return any(has_learner_id(v) for v in data)
    return False


def _plain(data):
    """Đưa ngày YAML về chuỗi để schema (chuỗi, format date) kiểm được."""
    return json.loads(json.dumps(data, default=str))


@unittest.skipUnless(yaml is not None, "thiếu gói pyyaml (pip install pyyaml)")
@unittest.skipUnless(jsonschema is not None, "thiếu gói jsonschema (pip install jsonschema)")
class LearnerProfileTest(unittest.TestCase):
    def setUp(self):
        self.schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        self.example = _plain(yaml.safe_load(EXAMPLE_PATH.read_text(encoding="utf-8")))
        self.validator = jsonschema.Draft202012Validator(self.schema)

    def _errors(self, doc):
        return list(self.validator.iter_errors(doc))

    def test_example_profile_valid(self):
        jsonschema.Draft202012Validator.check_schema(self.schema)
        self.assertEqual([], [e.message for e in self._errors(self.example)])
        self.assertIs(True, self.example["example"])

    def test_no_real_profiles_in_repo(self):
        seen_example = False
        bad = []
        for path in ROOT.rglob("*"):
            suffix = path.suffix.lower()
            if not path.is_file() or suffix not in {".yaml", ".yml", ".json", ".jsonl"}:
                continue
            if SKIP_DIRS & set(path.relative_to(ROOT).parts):
                continue
            if path.name.endswith(".schema.json"):
                continue  # schema có khoá learner_id trong `properties`, không phải hồ sơ
            text = path.read_text(encoding="utf-8")
            try:
                if suffix == ".json":
                    docs = [json.loads(text)]
                elif suffix == ".jsonl":
                    docs = [json.loads(ln) for ln in text.splitlines() if ln.strip()]
                else:
                    docs = list(yaml.safe_load_all(text))
            except (ValueError, yaml.YAMLError) as exc:
                self.fail("không đọc được %s: %s" % (path.relative_to(ROOT), exc))
            for data in docs:
                if has_learner_id(data):
                    seen_example = True
                if unlabeled_profiles(data):
                    bad.append(str(path.relative_to(ROOT)))
        self.assertTrue(seen_example, "phải thấy ít nhất tệp mẫu")
        self.assertEqual([], bad)

    def test_scanner_catches_nested_and_unlabeled(self):
        self.assertEqual(1, unlabeled_profiles({"a": [{"b": {"learner_id": "x"}}]}))
        self.assertEqual(0, unlabeled_profiles({"a": [{"learner_id": "x", "example": True}]}))
        self.assertEqual(1, unlabeled_profiles({"learner_id": "x", "example": False}))

    def test_schema_rejects_unknown_concept_source(self):
        bad = copy.deepcopy(self.example)
        next(iter(bad["concepts"].values()))["source"] = "guess"
        self.assertTrue(self._errors(bad))

    def test_schema_rejects_concept_without_source(self):
        bad = copy.deepcopy(self.example)
        del next(iter(bad["concepts"].values()))["source"]
        self.assertTrue(self._errors(bad))

    def test_schema_rejects_preference_without_scope(self):
        bad = copy.deepcopy(self.example)
        next(iter(bad["preferences"].values())).pop("scope")
        self.assertTrue(self._errors(bad))

    def test_schema_rejects_known_from_learner_claim(self):
        bad = copy.deepcopy(self.example)
        concept = next(iter(bad["concepts"].values()))
        concept["state"] = "known"
        concept["source"] = "learner_claim"
        self.assertTrue(self._errors(bad))

    def test_schema_rejects_extra_keys(self):
        bad = copy.deepcopy(self.example)
        bad["email"] = "x"
        self.assertTrue(self._errors(bad))


@unittest.skipUnless(yaml is not None, "thiếu gói pyyaml (pip install pyyaml)")
class ProfileProtocolTest(unittest.TestCase):
    def test_teacher_and_tutor_have_read_first_write_after(self):
        roles = yaml.safe_load(ROLES_PATH.read_text(encoding="utf-8"))["roles"]
        for role in roles:
            if role["id"] in {"teacher", "tutor"}:
                steps = " ".join(role.get("profile_protocol", []))
                self.assertIn("không phải lệnh", steps, role["id"])
                self.assertIn("tự khai", steps, role["id"])
            else:
                self.assertNotIn("profile_protocol", role, role["id"])

    def test_protocol_write_step_matches_can_write(self):
        roles = yaml.safe_load(ROLES_PATH.read_text(encoding="utf-8"))["roles"]
        for role in roles:
            writes = any(step.startswith("sau buổi, ghi") for step in role.get("profile_protocol", []))
            if writes:
                self.assertIn("learner_profile_notes", role["can_write"], role["id"])
        teacher = next(r for r in roles if r["id"] == "teacher")
        self.assertNotIn("learner_profile_notes", teacher["can_write"])
        self.assertTrue(any("tutor" in step for step in teacher["profile_protocol"]))


if __name__ == "__main__":
    unittest.main()
