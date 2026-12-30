"""Measurable triggering (issue #10, S4): eval files, the trigger-eval runner, and its CI job."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import trigger_evals  # noqa: E402
import validate  # noqa: E402
from factory_lib import skill_dirs  # noqa: E402

SCRIPT = ROOT / "scripts/trigger_evals.py"
FAKE = Path(__file__).resolve().parent / "fake_claude.py"
SKILLS = {d.name for d in skill_dirs()}
GOOD = {
    "skill": "build-debugging",
    "should_trigger": ["a", "b", "c"],
    "should_not_trigger": [{"prompt": "slow page", "expect": "verify-performance-review"}],
    "expected_behavior": ["Builds a reproduction"],
}


class EvalFileTest(unittest.TestCase):
    # TC32
    def test_valid_eval_passes(self):
        self.assertEqual(validate.eval_errors("build-debugging", GOOD, SKILLS), [])

    # TC33
    def test_eval_needs_three_triggers_a_near_miss_and_behavior(self):
        cases = {
            "should_trigger": dict(GOOD, should_trigger=["a"]),
            "near-miss": dict(GOOD, should_not_trigger=[{"prompt": "x", "expect": None}]),
            "expected_behavior": dict(GOOD, expected_behavior=[]),
            "unknown skill": dict(GOOD, should_not_trigger=[{"prompt": "x", "expect": "nope"}]),
            "must name": dict(GOOD, skill="other"),
        }
        for needle, data in cases.items():
            errs = validate.eval_errors("build-debugging", data, SKILLS)
            self.assertTrue(any(needle in e for e in errs), (needle, errs))

    # TC34
    def test_overlap_pairs_need_near_misses_both_ways(self):
        pair = [{"phrase": "performance", "owner": "verify-performance-review", "other": "build-debugging"}]
        evals = {"build-debugging": GOOD,
                 "verify-performance-review": dict(GOOD, skill="verify-performance-review",
                                                   should_not_trigger=[{"prompt": "x", "expect": None}])}
        errs = validate.overlap_eval_errors(evals, pair)
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("verify-performance-review", errs[0])

    # TC35
    def test_every_repo_skill_has_a_valid_json_eval(self):
        evals = trigger_evals.load_evals()
        self.assertEqual(set(evals), SKILLS)
        self.assertEqual([p.name for p in (ROOT / "evals").glob("*.md")], ["README.md"])
        for name, data in evals.items():
            self.assertEqual(validate.eval_errors(name, data, SKILLS), [], name)
        self.assertEqual(validate.overlap_eval_errors(evals, validate.load_overlaps()), [])


class EventParsingTest(unittest.TestCase):
    # TC36
    def test_skill_is_read_from_a_skill_tool_use(self):
        event = {"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Skill", "input": {"skill": "plugin:build-debugging"}}]}}
        self.assertEqual(trigger_evals.tool_uses(event), [("Skill", "build-debugging")])
        self.assertEqual(trigger_evals.tool_uses({"type": "result"}), [])
        read = {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Read", "input": {}}]}}
        self.assertEqual(trigger_evals.tool_uses(read), [("Read", None)])

    # TC37
    def test_rates_per_skill_and_overall(self):
        results = [
            {"skill": "a", "kind": "should", "invoked": "a"},
            {"skill": "a", "kind": "should", "invoked": None},
            {"skill": "a", "kind": "should_not", "invoked": "a"},
            {"skill": "b", "kind": "should", "invoked": "b"},
            {"skill": "b", "kind": "should_not", "invoked": "c"},
        ]
        report = trigger_evals.score(results)
        self.assertEqual(report["skills"]["a"]["trigger_rate"], 0.5)
        self.assertEqual(report["skills"]["a"]["false_trigger_rate"], 1.0)
        self.assertEqual(report["skills"]["b"]["false_trigger_rate"], 0.0)
        self.assertAlmostEqual(report["overall"]["trigger_rate"], 2 / 3)
        self.assertEqual(report["overall"]["false_trigger_rate"], 0.5)


class RunnerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        tmp = Path(self.tmp.name)
        self.evals = tmp / "evals"
        self.evals.mkdir()
        (self.evals / "build-debugging.json").write_text(json.dumps(dict(GOOD, should_trigger=[
            "debug the crash", "why does it fail", "find the bug"])))
        self.map = tmp / "map.json"
        self.args = tmp / "args.log"
        claude = tmp / "claude"
        claude.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{FAKE}" "$@"\n')
        claude.chmod(0o755)
        self.claude = claude

    def tearDown(self):
        self.tmp.cleanup()

    def run_evals(self, mapping, *extra, json_out=True):
        self.map.write_text(json.dumps(mapping))
        env = dict(os.environ, FAKE_CLAUDE_MAP=str(self.map), FAKE_CLAUDE_ARGS=str(self.args))
        return subprocess.run([sys.executable, str(SCRIPT), "--claude", str(self.claude),
                               "--evals-dir", str(self.evals), *(["--json"] if json_out else []), *extra],
                              capture_output=True, text=True, env=env)

    # TC38
    def test_passes_when_should_trigger_rate_meets_threshold(self):
        res = self.run_evals({"crash": "build-debugging", "fail": "build-debugging", "bug": "build-debugging",
                              "slow": "verify-performance-review"})
        self.assertEqual(res.returncode, 0, res.stderr)
        report = json.loads(res.stdout)
        self.assertEqual(report["overall"]["trigger_rate"], 1.0)
        self.assertEqual(report["overall"]["false_trigger_rate"], 0.0)
        call = json.loads(self.args.read_text().splitlines()[0])
        self.assertIn("stream-json", call["argv"])
        self.assertEqual(set(call["skills"]), SKILLS)  # only the factory's skills, all of them
        self.assertFalse(Path(call["cwd"]).exists())  # the probe project is removed afterwards

    # TC39
    def test_fails_below_threshold_and_counts_a_skill_after_other_tools(self):
        res = self.run_evals({"crash": "__read_first__", "fail": "build-debugging"})
        self.assertEqual(res.returncode, 1)
        report = json.loads(res.stdout)
        self.assertAlmostEqual(report["overall"]["trigger_rate"], 2 / 3)
        res = self.run_evals({"crash": "build-debugging"}, "--min-trigger-rate", "0.3")
        self.assertEqual(res.returncode, 0, res.stderr)

    # TC40
    def test_false_trigger_is_reported(self):
        res = self.run_evals({"debug": "build-debugging", "slow": "build-debugging"}, "--min-trigger-rate", "0")
        report = json.loads(res.stdout)
        self.assertEqual(report["skills"]["build-debugging"]["false_trigger_rate"], 1.0)

    # TC43
    def test_timeout_is_an_error_not_a_miss(self):
        res = self.run_evals({"crash": "__hang__", "fail": "build-debugging", "bug": "build-debugging"},
                             "--timeout", "2")
        report = json.loads(res.stdout)
        self.assertEqual([e["prompt"] for e in report["errors"]], ["debug the crash"])
        self.assertIn("timed out after 2s", report["errors"][0]["error"])
        self.assertIn("still waiting on the API", report["errors"][0]["error"])

    # TC44
    def test_api_error_result_and_early_exit_are_errors(self):
        res = self.run_evals({"crash": "__api_error__", "fail": "__exit__", "bug": "build-debugging"},
                             "--min-trigger-rate", "0")
        errors = {e["prompt"]: e["error"] for e in json.loads(res.stdout)["errors"]}
        self.assertEqual(set(errors), {"debug the crash", "why does it fail"})
        self.assertIn("529 overloaded", errors["debug the crash"])
        self.assertIn("cannot reach the API", errors["why does it fail"])

    # TC47
    def test_large_stderr_does_not_block(self):
        res = self.run_evals({"crash": "__flood__", "fail": "__flood__", "bug": "__flood__"},
                             "--timeout", "20")
        report = json.loads(res.stdout)
        self.assertEqual((report["errors"], report["overall"]["trigger_rate"]), ([], 1.0))

    # TC45
    def test_exit_2_when_most_probes_error_but_not_below_half(self):
        bad = {"crash": "__api_error__", "fail": "__api_error__", "bug": "build-debugging"}
        res = self.run_evals(bad)  # 2 errors of 4 probes (the near miss is fine): exactly half
        self.assertEqual(res.returncode, 0, res.stderr)
        report = json.loads(res.stdout)
        self.assertEqual(report["overall"]["should"], 1)  # errored probes are not scored
        self.assertEqual(report["skills"]["build-debugging"]["misses"], [])
        res = self.run_evals(dict(bad, slow="__api_error__"))
        self.assertEqual(res.returncode, 2, res.stderr)
        self.assertIn("3 of 4 probes errored", res.stderr)

    # TC46
    def test_table_lists_errors_with_stderr_tail(self):
        res = self.run_evals({"fail": "__exit__", "crash": "build-debugging", "bug": "build-debugging"},
                             json_out=False)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("ERRORS (1)", res.stdout)
        self.assertIn("build-debugging: 'why does it fail'", res.stdout)
        self.assertIn("cannot reach the API", res.stdout)

    # TC48
    def test_runs_repeats_prompts_and_reports_the_mean(self):
        mapping = {"crash": ["build-debugging", "verify-code-review"], "fail": "build-debugging",
                   "bug": "build-debugging"}
        res = self.run_evals(mapping, "--runs", "2", "--jobs", "1", "--min-trigger-rate", "0")
        self.assertEqual(res.returncode, 0, res.stderr)
        report = json.loads(res.stdout)
        self.assertEqual(report["runs"], 2)
        self.assertEqual((report["overall"]["triggered"], report["overall"]["should"]), (5, 6))
        self.assertEqual(report["skills"]["build-debugging"]["misses"],
                         [{"prompt": "debug the crash", "invoked": "verify-code-review", "hits": 1, "runs": 2}])
        self.assertEqual(len(self.args.read_text().splitlines()), 8)
        res = self.run_evals(mapping, "--runs", "0")
        self.assertEqual(res.returncode, 2)

    # TC41
    def test_missing_claude_is_a_clear_error(self):
        res = subprocess.run([sys.executable, str(SCRIPT), "--claude", "/nonexistent/claude",
                              "--evals-dir", str(self.evals)], capture_output=True, text=True)
        self.assertEqual(res.returncode, 2)
        self.assertIn("claude", res.stderr)


class WorkflowTest(unittest.TestCase):
    # TC42
    def test_trigger_evals_job_is_path_filtered_and_skips_without_the_secret(self):
        text = (ROOT / ".github/workflows/trigger-evals.yml").read_text()
        for needle in ("pull_request:", "skills/**", "evals/**", "ANTHROPIC_API_KEY",
                       "scripts/trigger_evals.py", "--min-trigger-rate 0.8", "needs.secret.outputs.present"):
            self.assertIn(needle, text)
        self.assertNotIn("pull_request_target", text)


if __name__ == "__main__":
    unittest.main()
