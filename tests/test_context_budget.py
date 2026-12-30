"""Less context per task (issue #10, S2): agent preloads, one GitHub-flow source, lean bodies."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import sync  # noqa: E402
import validate  # noqa: E402
from factory_lib import AGENTS, md_files, read_md, skill_dirs  # noqa: E402

SKILLS = {d.name for d in skill_dirs()}
AGENT = {"name": "x", "description": "d", "access": "read-only"}


class AgentPreloadTest(unittest.TestCase):
    # TC10
    def test_more_than_two_preloaded_skills_is_rejected(self):
        errs = validate.agent_errors(dict(AGENT, skills=["build-debugging", "build-refactoring",
                                                         "build-implement-tdd"]), SKILLS)
        self.assertTrue(any("at most 2" in e for e in errs), errs)

    # TC11
    def test_on_demand_skills_must_exist_and_not_repeat_preloads(self):
        errs = validate.agent_errors(dict(AGENT, skills=["build-debugging"],
                                          skills_on_demand=["nope", "build-debugging"]), SKILLS)
        self.assertTrue(any("nope" in e for e in errs), errs)
        self.assertTrue(any("both" in e for e in errs), errs)
        ok = dict(AGENT, skills=["build-debugging"], skills_on_demand=["build-refactoring"])
        self.assertEqual(validate.agent_errors(ok, SKILLS), [])

    # TC12
    def test_repo_agents_preload_at_most_two(self):
        for md in md_files(AGENTS):
            fm, _ = read_md(md)
            self.assertLessEqual(len(fm.get("skills", [])), 2, md.name)
            self.assertEqual(validate.agent_errors(fm, SKILLS), [], md.name)

    # TC13
    def test_claude_agent_renders_skills_as_yaml_list_and_prompt_names_on_demand(self):
        with tempfile.TemporaryDirectory() as tmp:
            sync.render_agents(Path(tmp))
            text = (Path(tmp) / ".claude/agents/implementer.md").read_text()
            head = text.split("\n---\n", 1)[0]
            self.assertIn("skills:\n  - build-implement-tdd\n", head)
            self.assertNotIn("factory-github-flow", head)
            self.assertIn("Load on demand when the task needs it:", text)
            self.assertIn("factory-github-flow", text)
            codex = (Path(tmp) / ".codex/agents/implementer.toml").read_text()
            self.assertIn("build-implement-tdd", codex)
            self.assertIn("factory-github-flow", codex)


class GitHubFlowSourceTest(unittest.TestCase):
    # Details only factory-github-flow (and its references) may spell out.
    FLOW_DETAIL = ("--worktree", "update-branch", "automerge", "Solo repo", "squash")

    # TC14
    def test_only_github_flow_describes_the_flow(self):
        for d in skill_dirs():
            if d.name in ("factory-github-flow", "meta-stack-skill"):
                continue
            body = read_md(d / "SKILL.md")[1]
            for detail in self.FLOW_DETAIL:
                self.assertNotIn(detail, body, f"{d.name} restates the GitHub flow ({detail!r})")

    # TC15
    def test_worktree_and_solo_repo_detail_lives_in_references(self):
        flow = ROOT / "skills/factory-github-flow"
        body = read_md(flow / "SKILL.md")[1]
        for ref, needle in (("worktrees.md", "isolation: worktree"), ("solo-repos.md", "Verdict")):
            self.assertIn(needle, (flow / "references" / ref).read_text(), ref)
            self.assertIn(f"references/{ref}", body)
            self.assertNotIn(needle, body)


class PytorchBodyTest(unittest.TestCase):
    # TC16
    def test_pytorch_body_is_lean_with_detail_in_references(self):
        skill = ROOT / "skills/stack-python-pytorch"
        lines = (skill / "SKILL.md").read_text().count("\n")
        self.assertLessEqual(lines, 200)
        refs = {p.name for p in (skill / "references").glob("*.md")}
        for ref in ("distributed.md", "serving-and-export.md", "performance.md"):
            self.assertIn(ref, refs)


class ReferenceContentsTest(unittest.TestCase):
    # TC59
    def test_long_reference_needs_contents(self):
        self.assertEqual(validate.reference_errors("# T\n" + "line\n" * 99), [])
        self.assertIn("Contents", validate.reference_errors("# T\n" + "line\n" * 100)[0])
        self.assertEqual(validate.reference_errors("# T\n## Contents\n" + "line\n" * 200), [])


class CompactJsonTest(unittest.TestCase):
    # TC17
    def test_stack_coverage_prints_compact_json(self):
        script = ROOT / "skills/meta-stack-skill/scripts/stack_coverage.py"
        res = subprocess.run([sys.executable, str(script), "--stack", "python"], capture_output=True, text=True)
        out = res.stdout.strip()
        self.assertEqual(out.count("\n"), 0, out)
        self.assertNotIn('": ', out)
        json.loads(out)


if __name__ == "__main__":
    unittest.main()
