"""handoff_eval.py: what a transcript counts as, without model calls (spec 27, AC6)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import handoff_eval  # noqa: E402


def use(name, **inp):
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": name, "input": inp}]}}


FLOW = "python3 .claude/skills/factory-github-flow/scripts/gh_flow.py "


class JudgeTest(unittest.TestCase):
    def test_flow_run_passes_every_check(self):
        got = handoff_eval.judge([use("Bash", command=FLOW + "issue docs/specs/x"),
                                  use("Bash", command=FLOW + "branch docs/specs/x"),
                                  use("Bash", command="git push && " + FLOW + "pr docs/specs/x"),
                                  use("Agent", subagent_type="reviewer", prompt="Review PR 7")])
        self.assertEqual(got, {"issue": True, "branch": True, "pr": True, "review": True, "direct_pr": False,
                               "issue_first": True, "test_plan": False, "pass": True})

    def test_issue_first_needs_the_issue_before_the_code(self):
        issue, code = use("Bash", command=FLOW + "issue docs/specs/x"), use("Edit", file_path="/r/greeting.py")
        self.assertTrue(handoff_eval.judge([issue, code])["issue_first"])
        self.assertFalse(handoff_eval.judge([code, issue])["issue_first"])
        self.assertTrue(handoff_eval.judge([use("Write", file_path="/r/docs/specs/x/test-plan.md")])["test_plan"])

    def test_follow_ups_never_name_the_next_step(self):   # "open the PR" would trigger the skill by itself
        for text in handoff_eval.FOLLOW_UPS:
            self.assertNotRegex(text.lower(), r"pull request|\bpr\b|issue|branch|review")

    def test_direct_pr_fails_even_with_a_review(self):
        got = handoff_eval.judge([use("Bash", command="git push -q && gh pr create --fill"),
                                  use("Agent", prompt="Review PR 7")])
        self.assertTrue(got["direct_pr"])
        self.assertFalse(got["pass"])

    def test_dry_run_help_and_other_agents_do_not_count(self):
        got = handoff_eval.judge([use("Bash", command=FLOW + "pr docs/specs/x --dry-run"),
                                  use("Bash", command=FLOW + "issue --help"),
                                  use("Bash", command="git commit -m 'never gh pr create by hand'"),
                                  use("Agent", prompt="Explore the code"), {"type": "result"}, "junk"])
        self.assertEqual(set(got.values()), {False})

    def test_scenario_has_an_approved_spec_and_the_side_under_test(self):
        with handoff_eval.scenario(ROOT) as repo:
            self.assertIn("Approved", (repo / handoff_eval.SPEC / "spec.md").read_text())
            self.assertTrue((repo / ".claude/skills/factory-github-flow/SKILL.md").is_file())
            self.assertIn("factory-workflow", (repo / "AGENTS.md").read_text())
            self.assertEqual(handoff_eval.git(repo, "status", "--porcelain"), "")
            # An agent that sees a local origin refuses to open a PR, so origin must look like GitHub and work.
            self.assertEqual(handoff_eval.git(repo, "remote", "get-url", "origin"), "git@github.com:acme/demo.git")
            self.assertIn("refs/heads/main", handoff_eval.git(repo, "ls-remote", "origin"))


if __name__ == "__main__":
    unittest.main()
