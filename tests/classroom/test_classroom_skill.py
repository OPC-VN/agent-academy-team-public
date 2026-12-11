"""Kiểm sự ăn khớp giữa thẻ vai, lời nhắc và hướng dẫn lớp học."""

import unittest
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None

ROOT = Path(__file__).resolve().parents[2]
CLASSROOM = ROOT / "classroom"
PROMPTS = CLASSROOM / "data" / "prompts"
SKILL = ROOT / "skills" / "classroom-roles" / "SKILL.md"
ROLE_SAFETY = "Không dùng công cụ, không đọc tệp, không truy cập mạng."


@unittest.skipUnless(yaml is not None, "thiếu gói pyyaml (pip install pyyaml)")
class ClassroomSkillTest(unittest.TestCase):
    def test_role_prompts_follow_catalog(self) -> None:
        catalog = yaml.safe_load((CLASSROOM / "roles.yaml").read_text(encoding="utf-8"))
        for role in catalog["roles"]:
            with self.subTest(role=role["id"]):
                prompt_path = PROMPTS / f"{role['id']}.vi.md"
                self.assertTrue(prompt_path.is_file(), str(prompt_path))
                prompt = prompt_path.read_text(encoding="utf-8")
                if role["kind"] == "human_learner":
                    self.assertIn("Chỉ người học thật", prompt)
                    continue
                self.assertIn(ROLE_SAFETY, prompt)
                self.assertIn(f"tối đa {role['max_words_per_turn']} chữ", prompt)
                if role["kind"] == "learner":
                    self.assertIn("Không giảng ý chính", prompt)

    def test_existing_skill_routes_server_and_authoring(self) -> None:
        _, frontmatter, body = SKILL.read_text(encoding="utf-8").split("---", 2)
        self.assertEqual("classroom-roles", yaml.safe_load(frontmatter)["name"])
        self.assertIn("serve --mode standalone --engine fake", body)
        self.assertIn("classroom/schemas/roles.schema.json", body)
        self.assertIn("references/roles-and-rules.md", body)
        self.assertFalse((ROOT / "skills" / "classroom").exists())
        self.assertFalse((CLASSROOM / "data" / "roles.vi.yaml").exists())
        for kind in ("outline", "script", "quiz"):
            with self.subTest(kind=kind):
                self.assertTrue((PROMPTS / f"{kind}.vi.md").is_file())

    def test_classroom_governance_section(self) -> None:
        agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        heading = "## 5. Lớp học"
        self.assertIn(heading, agents)
        section = agents.split(heading, 1)[1].split("\n## ", 1)[0].splitlines()
        required = (
            "- `cargo test --workspace --locked --manifest-path classroom/Cargo.toml`",
            "- Mọi vai lớp học không dùng công cụ, không đọc tệp, không ra mạng.",
            "- Không ghi tên nguồn đã chắt lọc (distill) vào tệp của repo.",
        )
        for line in required:
            with self.subTest(rule=line):
                self.assertIn(line, section)
