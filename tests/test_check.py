import tempfile
import unittest
from pathlib import Path

from tools.check import ENTRY_LIMIT, PACKAGE_LIMIT, validate


class CheckTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.skill = self.root / "skills" / "01-update"
        (self.skill / "agents").mkdir(parents=True)
        (self.skill / "references").mkdir()
        self.entry = self.skill / "SKILL.md"
        self.entry.write_text(
            "---\nname: 01-update\ndescription: 项目维护时使用\n---\n"
            "# 零一更新\n\n[生产](references/production.md)\n",
            encoding="utf-8",
        )
        self.ui = self.skill / "agents" / "openai.yaml"
        self.ui.write_text(
            'interface:\n  display_name: "零一更新"\n'
            '  short_description: "体检项目与服务器积累，完成兼容升级、代码收敛、验证和安全发布"\n'
            '  default_prompt: "使用 $01-update 检查当前项目。"\n',
            encoding="utf-8",
        )
        (self.skill / "references" / "production.md").write_text("# 生产\n", encoding="utf-8")
        (self.root / "README.md").write_text(
            "# 示例\n\n[入口](skills/01-update/SKILL.md)\n", encoding="utf-8"
        )

    def test_chinese_display_name_is_independent_of_identifier(self):
        self.assertEqual(validate(self.root), [])

    def test_readme_can_link_to_skill_directory(self):
        (self.root / "README.md").write_text("[安装目录](skills/01-update)\n", encoding="utf-8")
        self.assertEqual(validate(self.root), [])

    def test_malformed_frontmatter(self):
        self.entry.write_text("# Missing metadata\n", encoding="utf-8")
        self.assertTrue(validate(self.root))

    def test_invalid_yaml_is_reported(self):
        self.entry.write_text("---\nname: [broken\n---\n", encoding="utf-8")
        self.assertTrue(validate(self.root))

    def test_wrong_identifier(self):
        self.entry.write_text(self.entry.read_text().replace("name: 01-update", "name: other"))
        self.assertTrue(validate(self.root))

    def test_invalid_interface_type(self):
        self.ui.write_text("interface: []\n", encoding="utf-8")
        self.assertTrue(validate(self.root))

    def test_default_prompt_requires_correct_invocation(self):
        self.ui.write_text(self.ui.read_text().replace("$01-update", "$01-update-other"))
        self.assertTrue(validate(self.root))

    def test_missing_resource(self):
        (self.skill / "references" / "production.md").unlink()
        self.assertTrue(validate(self.root))

    def test_reference_cannot_escape_skill_even_into_repository(self):
        (self.root / "private.md").write_text("private\n")
        with self.entry.open("a") as output:
            output.write("\n[escape](../../private.md)\n")
        self.assertTrue(validate(self.root))

    def test_encoded_path_cannot_escape_skill(self):
        (self.root / "private.md").write_text("private\n")
        with self.entry.open("a") as output:
            output.write("\n[escape](%2e%2e/%2e%2e/private.md)\n")
        self.assertTrue(validate(self.root))

    def test_titled_local_links_are_checked(self):
        with self.entry.open("a") as output:
            output.write('\n[missing](references/missing.md "title")\n')
        self.assertTrue(validate(self.root))

    def test_reference_style_links_are_checked(self):
        (self.root / "outside.md").write_text("outside\n")
        with self.entry.open("a") as output:
            output.write("\n[escape][production]\n\n[production]: ../../outside.md\n")
        self.assertTrue(validate(self.root))

    def test_html_local_links_are_checked(self):
        with self.entry.open("a") as output:
            output.write('\n<a href="../../missing.md">outside</a>\n')
        self.assertTrue(validate(self.root))

    def test_documented_link_example_is_not_a_dependency(self):
        with self.entry.open("a") as output:
            output.write('\n```markdown\n[example](missing.md "title")\n```\n')
        self.assertEqual(validate(self.root), [])

    def test_skill_directory_cannot_be_symlink(self):
        outside = self.root / "external-skill"
        self.skill.rename(outside)
        self.skill.symlink_to(outside, target_is_directory=True)
        self.assertTrue(validate(self.root))

    def test_skills_parent_cannot_be_symlink(self):
        parent = self.root / "skills"
        outside = self.root / "external-skills"
        parent.rename(outside)
        parent.symlink_to(outside, target_is_directory=True)
        self.assertTrue(validate(self.root))

    def test_interface_directory_cannot_be_symlink(self):
        outside = self.root / "outside-agents"
        (self.skill / "agents").rename(outside)
        (self.skill / "agents").symlink_to(outside, target_is_directory=True)
        self.assertTrue(validate(self.root))

    def test_linked_resource_cannot_be_external_symlink(self):
        resource = self.skill / "references" / "production.md"
        resource.unlink()
        (self.root / "outside.md").write_text("outside\n")
        resource.symlink_to(self.root / "outside.md")
        self.assertTrue(validate(self.root))

    def test_unicode_resource_reference(self):
        (self.skill / "references" / "资料.md").write_text("# 资料\n", encoding="utf-8")
        with self.entry.open("a", encoding="utf-8") as output:
            output.write("\n[资料](references/%E8%B5%84%E6%96%99.md#说明)\n")
        self.assertEqual(validate(self.root), [])

    def test_entry_budget(self):
        with self.entry.open("a") as output:
            output.write("x" * ENTRY_LIMIT)
        self.assertTrue(validate(self.root))

    def test_package_budget(self):
        (self.skill / "oversized.bin").write_bytes(b"x" * PACKAGE_LIMIT)
        self.assertTrue(validate(self.root))


if __name__ == "__main__":
    unittest.main()
