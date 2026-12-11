"""Kiểm hợp đồng v1 và dữ liệu bộ vai lớp học.

Gói cần cài: `pyyaml`, `jsonschema`. Test phân giải tham chiếu còn cần `referencing`.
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
try:
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012
except ImportError:  # pragma: no cover
    Registry = None

ROOT = Path(__file__).resolve().parents[2]
CLASSROOM = ROOT / "classroom"
SCHEMA_PATH = CLASSROOM / "schemas" / "roles.schema.json"
LEGACY_SCHEMA_PATH = CLASSROOM / "roles.schema.json"
ROLES_PATH = CLASSROOM / "roles.yaml"

TURN_RULE_KEYS = {
    "teacher_first",
    "no_repeat_in_turn",
    "max_roles_per_turn",
    "only_human_learner_commands",
    "role_output_is_data",
}


@unittest.skipUnless(yaml is not None, "thiếu gói pyyaml (pip install pyyaml)")
@unittest.skipUnless(jsonschema is not None, "thiếu gói jsonschema (pip install jsonschema)")
class RolesSchemaTest(unittest.TestCase):
    def setUp(self):
        self.schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        self.doc = yaml.safe_load(ROLES_PATH.read_text(encoding="utf-8"))
        self.validator = jsonschema.Draft202012Validator(self.schema)

    def _errors(self, doc):
        return list(self.validator.iter_errors(doc))

    def test_roles_yaml_valid(self):
        jsonschema.Draft202012Validator.check_schema(self.schema)
        self.assertEqual([], [e.message for e in self._errors(self.doc)])
        self.assertGreaterEqual(len(self.doc["roles"]), 6)

    @unittest.skipUnless(Registry is not None, "thiếu gói referencing (pip install referencing)")
    def test_legacy_schema_delegates_to_v1(self) -> None:
        legacy = json.loads(LEGACY_SCHEMA_PATH.read_text(encoding="utf-8"))
        jsonschema.Draft202012Validator.check_schema(legacy)
        self.assertEqual("schemas/roles.schema.json", legacy.get("$ref"))
        self.assertNotIn("properties", legacy)
        registry = Registry().with_resources(
            [
                (LEGACY_SCHEMA_PATH.as_uri(), DRAFT202012.create_resource(legacy)),
                (SCHEMA_PATH.as_uri(), DRAFT202012.create_resource(self.schema)),
            ]
        )
        validator = jsonschema.Draft202012Validator(
            {"$ref": LEGACY_SCHEMA_PATH.as_uri()}, registry=registry
        )
        self.assertTrue(validator.is_valid(self.doc))
        bad = copy.deepcopy(self.doc)
        bad["turn_rules"]["max_roles_per_turn"] = 3
        self.assertFalse(validator.is_valid(bad))

    def test_learner_cannot_write(self):
        learners = [r for r in self.doc["roles"] if r["kind"] == "learner"]
        self.assertGreaterEqual(len(learners), 2)
        for role in learners:
            self.assertEqual([], role["can_write"], role["id"])

    def test_schema_rejects_unknown_write(self):
        bad = copy.deepcopy(self.doc)
        bad["roles"][0]["can_write"] = ["material"]
        self.assertTrue(self._errors(bad))

    def test_director_cannot_read_material(self):
        directors = [r for r in self.doc["roles"] if r["kind"] == "director"]
        self.assertEqual(1, len(directors))
        self.assertNotIn("material", directors[0]["can_read"])

    def test_turn_rules_complete(self):
        rules = self.doc["turn_rules"]
        self.assertEqual(TURN_RULE_KEYS, set(rules))
        self.assertEqual(2, rules["max_roles_per_turn"])
        bad = copy.deepcopy(self.doc)
        del bad["turn_rules"]["role_output_is_data"]
        self.assertTrue(self._errors(bad))

    def test_schema_rejects_extra_keys(self):
        bad = copy.deepcopy(self.doc)
        bad["roles"][0]["admin"] = True
        self.assertTrue(self._errors(bad))

    def test_schema_rejects_learner_write(self):
        for kind in ("learner", "human_learner"):
            bad = copy.deepcopy(self.doc)
            role = next(r for r in bad["roles"] if r["kind"] == kind)
            role["can_write"] = ["board"]
            self.assertTrue(self._errors(bad), kind)

    def test_schema_rejects_more_than_thirty_learner_words(self) -> None:
        for index, role in enumerate(self.doc["roles"]):
            if role["kind"] != "learner":
                continue
            with self.subTest(role=role["id"]):
                self.assertLessEqual(role["max_words_per_turn"], 30)
                bad = copy.deepcopy(self.doc)
                bad["roles"][index]["max_words_per_turn"] = 31
                self.assertIn(
                    ("roles", index, "max_words_per_turn"),
                    {tuple(error.absolute_path) for error in self._errors(bad)},
                )

    def test_schema_rejects_profile_notes_for_non_tutor(self):
        for kind in ("teacher", "assistant", "learner", "director", "human_learner"):
            bad = copy.deepcopy(self.doc)
            role = next(r for r in bad["roles"] if r["kind"] == kind)
            role["can_write"] = ["learner_profile_notes"]
            self.assertTrue(self._errors(bad), kind)

    def test_schema_rejects_learner_and_director_reading_profile(self):
        for kind in ("learner", "director"):
            bad = copy.deepcopy(self.doc)
            role = next(r for r in bad["roles"] if r["kind"] == kind)
            role["can_read"].append("learner_profile")
            self.assertTrue(self._errors(bad), kind)

    def test_schema_rejects_director_reading_material(self):
        bad = copy.deepcopy(self.doc)
        next(r for r in bad["roles"] if r["kind"] == "director")["can_read"].append("material")
        self.assertTrue(self._errors(bad))

    def test_schema_rejects_weakened_turn_rules(self):
        for key, value in [("teacher_first", False), ("role_output_is_data", False),
                           ("no_repeat_in_turn", False), ("only_human_learner_commands", False),
                           ("max_roles_per_turn", 4)]:
            bad = copy.deepcopy(self.doc)
            bad["turn_rules"][key] = value
            self.assertTrue(self._errors(bad), key)


if __name__ == "__main__":
    unittest.main()
