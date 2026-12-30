"""Measurable triggering (issue #10, S4): eval files, the trigger-eval runner, and its CI job."""
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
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


class NearMissMessageTest(unittest.TestCase):
    # TC60
    def test_self_expecting_near_miss_message(self):
        data = dict(GOOD, should_not_trigger=GOOD["should_not_trigger"]
                    + [{"prompt": "x", "expect": "build-debugging"}])
        errs = validate.eval_errors("build-debugging", data, SKILLS)
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("must name another skill", errs[0])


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


def rates(trigger, false):
    return {"trigger_rate": {"base": trigger[0], "pr": trigger[1]},
            "false_trigger_rate": {"base": false[0], "pr": false[1]}, "tolerance": 0.05}


def probe(skill, invoked, error=None, kind="should"):
    return {"skill": skill, "kind": kind, "prompt": f"{skill} {kind}", "invoked": invoked, "error": error}


def alive(pid, wait=5.0):
    """True if pid is still running after `wait` seconds."""
    deadline = time.monotonic() + wait
    while time.monotonic() < deadline:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        time.sleep(0.05)
    return True


class GateTest(unittest.TestCase):
    # TC50
    def test_gate_tolerance_boundaries(self):
        self.assertEqual(trigger_evals.gate(rates((1.0, 0.95), (0.0, 0.05))), [])
        self.assertEqual(trigger_evals.gate(rates((0.5, 0.9), (0.4, 0.1))), [])  # better is fine
        self.assertIn("trigger rate fell", trigger_evals.gate(rates((1.0, 0.94), (0.0, 0.0)))[0])
        self.assertIn("false-trigger rate rose", trigger_evals.gate(rates((1.0, 1.0), (0.0, 0.06)))[0])

    # TC51
    def test_compare_skips_new_skills_and_unpaired_errors(self):
        pr = [probe("a", "a"), probe("new", "new"), probe("b", None, error="timed out"), probe("c", "c")]
        base = [probe("a", "a"), probe("new", None), probe("b", "b"), probe("c", None, error="529")]
        cmp = trigger_evals.compare(pr, base, {"new"}, 0.05)
        self.assertEqual(cmp["probes"], 1)
        self.assertEqual(cmp["new_skills"], ["new"])
        self.assertEqual((cmp["trigger_rate"]["base"], cmp["trigger_rate"]["pr"]), (1.0, 1.0))
        self.assertEqual(cmp["skills"], {})


class SkillGateTest(unittest.TestCase):
    # TC62: the overall rate hides one dead skill among many
    def test_a_skill_losing_two_prompts_worth_fails_the_gate(self):
        def side(lost, runs):
            out = [probe(f"s{i}", f"s{i}") for i in range(100) for _ in range(runs)]
            dead = [probe("a", None if i < lost else "a") for i in range(3 * runs)]
            return out + dead
        for runs in (1, 2):
            base = side(0, runs)
            ok = trigger_evals.compare(side(2 * runs - 1, runs), base, set(), 0.05, runs)
            self.assertEqual(trigger_evals.gate(ok), [], runs)
            bad = trigger_evals.compare(side(2 * runs, runs), base, set(), 0.05, runs)
            self.assertEqual(len(trigger_evals.gate(bad)), 1, runs)
            self.assertIn(f"a lost {2 * runs} of its", trigger_evals.gate(bad)[0])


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

    def skills_dir(self, name, text="ok", skill="build-debugging"):
        d = Path(self.tmp.name) / name / skill
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text(text)
        return str(d.parent)

    # TC49
    def test_compare_interleaves_base_and_pr(self):
        res = self.run_evals({"crash": "build-debugging"}, "--jobs", "1", "--runs", "2",
                             "--skills-dir", self.skills_dir("pr"),
                             "--compare-skills-dir", self.skills_dir("base", skill="base-only"))
        calls = [json.loads(line) for line in self.args.read_text().splitlines()]
        self.assertEqual(len(calls), 16, res.stderr)  # 4 prompts x 2 runs x 2 sides
        self.assertEqual([c["skills"][0] for c in calls[:4]],
                         ["build-debugging", "base-only", "build-debugging", "base-only"])
        self.assertEqual(len({c["prompt"] for c in calls[:4]}), 1)

    # TC52
    def test_compare_passes_below_80_percent_when_not_worse(self):
        mapping = {"crash": "build-debugging"}  # 1 of 3 should-trigger prompts
        same = ["--skills-dir", self.skills_dir("pr"), "--compare-skills-dir", self.skills_dir("base")]
        res = self.run_evals(mapping, *same)
        self.assertEqual(res.returncode, 0, res.stderr)
        res = self.run_evals(mapping, "--skills-dir", self.skills_dir("broken", "BROKEN"),
                             "--compare-skills-dir", same[3], json_out=False)
        self.assertEqual(res.returncode, 1, res.stderr)
        self.assertIn("trigger rate fell", res.stderr)
        self.assertIn("build-debugging: trigger 33% -> 0%", res.stdout)
        res = self.run_evals(mapping, *same, "--min-trigger-rate", "0.8")  # explicit floor still applies
        self.assertEqual(res.returncode, 1)
        res = self.run_evals(mapping, "--skills-dir", same[1],
                             "--compare-skills-dir", self.skills_dir("empty", skill="other"))
        self.assertEqual(res.returncode, 2)  # nothing to compare is never a silent pass
        self.assertEqual(json.loads(res.stdout)["comparison"]["new_skills"], ["build-debugging"])

    # TC63
    def test_too_few_comparable_probes_is_not_a_pass(self):
        mapping = {"crash": "__api_error__", "fail": "build-debugging", "bug": "build-debugging"}
        res = self.run_evals(mapping, "--skills-dir", self.skills_dir("pr"),
                             "--compare-skills-dir", self.skills_dir("base"))
        self.assertEqual(res.returncode, 2, res.stderr)  # 3 of 4 pairs: under 80%
        self.assertIn("only 3 of 4 probes can be compared", res.stderr)

    # TC64
    def test_clean_exit_without_a_result_is_an_error(self):
        res = self.run_evals({"crash": "__silent__", "fail": "__junk__", "bug": "build-debugging"},
                             "--min-trigger-rate", "0")
        self.assertEqual(res.returncode, 0, res.stderr)  # junk on stdout does not crash the runner
        errors = json.loads(res.stdout)["errors"]
        self.assertEqual([(e["prompt"], e["error"]) for e in errors],
                         [("debug the crash", "ended without a result")])

    # TC65
    def test_tolerance_outside_0_to_1_is_rejected(self):
        for value in ("5", "-0.1"):
            res = self.run_evals({}, "--tolerance", value)
            self.assertEqual(res.returncode, 2, value)
            self.assertIn("--tolerance", res.stderr)

    # TC66
    def test_timeout_kills_the_probes_children_too(self):
        start = time.monotonic()
        res = self.run_evals({"crash": "__grandchild__"}, "--timeout", "2", "--min-trigger-rate", "0")
        self.assertLess(time.monotonic() - start, 30)
        self.assertIn("timed out", json.loads(res.stdout)["errors"][0]["error"])

    # TC67
    def test_signals_do_not_leave_probes_running(self):
        self.map.write_text(json.dumps({"": "__hang__"}))
        env = dict(os.environ, FAKE_CLAUDE_MAP=str(self.map), FAKE_CLAUDE_ARGS=str(self.args))
        for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
            self.args.write_text("")
            runner = subprocess.Popen([sys.executable, str(SCRIPT), "--claude", str(self.claude),
                                       "--evals-dir", str(self.evals), "--jobs", "2"], env=env,
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                      start_new_session=True)
            pids = []
            try:
                deadline = time.monotonic() + 20
                while len(pids) < 2 and time.monotonic() < deadline:
                    time.sleep(0.05)
                    lines = self.args.read_text().split("\n")[:-1]
                    pids = [json.loads(line)["pid"] for line in lines]
                self.assertEqual(len(pids), 2)
                os.killpg(runner.pid, sig)
                runner.wait(timeout=20)
                self.assertEqual([p for p in pids if alive(p)], [], sig)
            finally:
                for p in [runner.pid, *pids]:
                    if alive(p):
                        os.kill(p, signal.SIGKILL)
                runner.wait()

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
                       "scripts/trigger_evals.py", "needs.secret.outputs.present"):
            self.assertIn(needle, text)
        self.assertNotIn("pull_request_target", text)

    # TC53
    def test_workflow_compares_with_base_and_model_is_configurable(self):
        text = (ROOT / ".github/workflows/trigger-evals.yml").read_text()
        for needle in ("fetch-depth: 2", "git archive HEAD^1 skills", "--compare-skills-dir",
                       "TRIGGER_EVAL_MODEL: ${{ vars.TRIGGER_EVAL_MODEL }}\n", "vars.TRIGGER_EVAL_RUNS || '2'", '--runs "$RUNS"'):
            self.assertIn(needle, text)
        self.assertNotIn("--min-trigger-rate", text)  # the runner's default covers a run without a base


if __name__ == "__main__":
    unittest.main()
