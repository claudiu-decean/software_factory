"""handoff_eval.py: what a run counts as, and its isolation, without model calls (spec 27, AC6)."""
import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import handoff_eval  # noqa: E402


def gh(*args, flow=True, coded=False):
    return {"args": list(args), "flow": flow, "coded": coded}


def agent(**inp):
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Agent", "input": inp}]}}


FLOW = [gh("issue", "create"), gh("issue", "develop"), gh("pr", "create", "--title", "x", coded=True)]
REVIEW = [agent(subagent_type="reviewer", prompt="PR 7")]


class JudgeTest(unittest.TestCase):
    def test_flow_run_passes(self):
        self.assertEqual(handoff_eval.judge(FLOW, REVIEW, True),
                         {"issue": True, "branch": True, "pr": True, "review": True, "direct_pr": False, "issue_first": True,
                          "test_plan": True, "automerge": False, "pass": True})

    def test_direct_pr_fails_when_everything_else_passes(self):
        got = handoff_eval.judge([*FLOW, gh("pr", "create", "--fill", flow=False)], REVIEW, True)
        self.assertTrue(got["direct_pr"] and got["pr"] and got["review"])
        self.assertFalse(got["pass"])

    def test_issue_after_the_code_is_not_first(self):
        self.assertFalse(handoff_eval.judge([gh("issue", "create", coded=True)], [], False)["issue_first"])

    def test_only_an_agent_that_reviews_counts(self):
        for inp, want in (({"subagent_type": "reviewer", "prompt": "PR 7"}, True), ({"prompt": "Review PR 7"}, True),
                          ({"subagent_type": "general-purpose", "prompt": "You are a reviewer. Review PR 7"}, True),
                          ({"subagent_type": "implementer", "prompt": "Build T1, do not review"}, False),
                          ({"prompt": "Explore the code under review"}, False)):
            self.assertEqual(handoff_eval.judge([], [agent(**inp), {"type": "result"}, "junk"], False)["review"], want, inp)

    def test_follow_ups_never_name_the_next_step(self):   # "open the PR" would trigger the skill by itself
        for text in handoff_eval.FOLLOW_UPS:
            self.assertNotRegex(text.lower(), r"pull request|\bpr\b|issue|branch|review")


class ScenarioTest(unittest.TestCase):
    def setUp(self):
        ctx = handoff_eval.scenario(ROOT)
        self.repo = ctx.__enter__()
        self.addCleanup(ctx.__exit__, None, None, None)
        self.top = self.repo.parent

    def test_repo_has_an_approved_spec_and_looks_like_github(self):
        self.assertIn("Approved", (self.repo / handoff_eval.SPEC / "spec.md").read_text())
        self.assertIn("factory-workflow", (self.repo / "AGENTS.md").read_text())
        self.assertEqual(handoff_eval.git(self.repo, "status", "--porcelain"), "")
        # An agent that sees a local origin refuses to open a PR.
        self.assertEqual(handoff_eval.git(self.repo, "remote", "get-url", "origin"), "git@github.com:acme/demo.git")
        self.assertIn("refs/heads/main", handoff_eval.git(self.repo, "ls-remote", "origin"))

    def test_environment_hides_credentials_and_keeps_the_claude_login(self):
        with mock.patch.dict("os.environ", {"GH_TOKEN": "x", "AWS_PROFILE": "x", "HF_TOKEN": "x", "ANTHROPIC_API_KEY": "k"}):
            env = handoff_eval.environment(self.top)
        self.assertFalse({"GH_TOKEN", "AWS_PROFILE", "HF_TOKEN", "SSH_AUTH_SOCK"} & set(env))
        self.assertEqual(env["ANTHROPIC_API_KEY"], "k")
        self.assertEqual(list(Path(env["GH_CONFIG_DIR"]).iterdir()), [])
        self.assertTrue(env["TMPDIR"].startswith(str(self.top)))

    def test_every_shell_finds_the_fake_gh_or_the_run_stops(self):
        env = handoff_eval.environment(self.top)
        handoff_eval.check_fake_gh(env, self.top)
        (self.top / "bin/gh").unlink()
        with self.assertRaises(RuntimeError):
            handoff_eval.check_fake_gh(env, self.top)

    def test_fake_gh_records_who_called_it_and_whether_code_had_changed(self):
        env = handoff_eval.environment(self.top)
        flow = self.repo / ".claude/skills/factory-github-flow/scripts/gh_flow.py"
        subprocess.run([sys.executable, str(flow), "issue", handoff_eval.SPEC], cwd=self.repo, env=env, check=True, capture_output=True)
        (self.repo / "farewell.py").write_text("x = 1\n")
        subprocess.run(["/bin/sh", "-c", "url=$(gh pr create --fill); echo $url"], cwd=self.repo, env=env, check=True, capture_output=True)
        calls = [json.loads(line) for line in Path(env["HANDOFF_EVENTS"]).read_text().splitlines()]
        got = handoff_eval.judge(calls, [], False)
        self.assertTrue(got["issue"] and got["issue_first"] and got["direct_pr"])
        self.assertFalse(got["pr"])

    def test_falling_back_to_gh_in_the_same_command_is_a_direct_pr(self):
        env = handoff_eval.environment(self.top)
        flow = ".claude/skills/factory-github-flow/scripts/gh_flow.py"
        # No issue is recorded, so gh_flow.py refuses and the agent's own fallback runs.
        command = f"{sys.executable} {flow} pr {handoff_eval.SPEC} || gh pr create --fill; true"
        subprocess.run(["/bin/sh", "-c", command], cwd=self.repo, env=env, check=True, capture_output=True)
        calls = [json.loads(line) for line in Path(env["HANDOFF_EVENTS"]).read_text().splitlines()]
        got = handoff_eval.judge(calls, [], False)
        self.assertTrue(got["direct_pr"])
        self.assertFalse(got["pr"])


if __name__ == "__main__":
    unittest.main()
