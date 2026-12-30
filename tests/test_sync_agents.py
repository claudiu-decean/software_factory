"""sync.py agent rendering: lean preloads, on-demand skills, Claude YAML list, Skill tool for read-only."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import sync  # noqa: E402
from factory_lib import parse_frontmatter  # noqa: E402


class SyncAgentsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name)
        sync.render_agents(cls.out)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_claude_skills_is_a_yaml_list_of_preloads_only(self):
        text = (self.out / ".claude/agents/implementer.md").read_text()
        fm_block = text.split("---")[1]
        self.assertIn("skills:\n  - build-implement-tdd\n", fm_block)
        self.assertNotIn("build-debugging", fm_block)              # on-demand, not preloaded
        self.assertIn("load when relevant", text.lower())
        self.assertIn("build-debugging", text)                       # still named in the prompt

    def test_read_only_claude_roles_can_load_skills(self):
        text = (self.out / ".claude/agents/reviewer.md").read_text()
        tools = [line for line in text.splitlines() if line.startswith("tools:")][0]
        self.assertIn("Skill", tools)

    def test_other_tools_name_every_skill_in_the_prompt(self):
        for path in (".codex/agents/sre.toml", ".github/agents/sre.agent.md", ".gemini/agents/sre.md"):
            text = (self.out / path).read_text()
            for s in ("ops-incident-response", "ops-observability", "ops-database-migration"):
                self.assertIn(s, text, path)

    def test_canonical_agents_preload_at_most_two(self):
        for md in (ROOT / "agents").glob("*.md"):
            fm, _ = parse_frontmatter(md.read_text())
            self.assertLessEqual(len(fm.get("skills") or []), 2, md.name)


if __name__ == "__main__":
    unittest.main()
