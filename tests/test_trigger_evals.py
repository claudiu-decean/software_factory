"""trigger_evals.py against a fake `claude` (no network, no cost)."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "trigger_evals.py"
FAKE = Path(__file__).resolve().parent / "fake_claude.py"


class TriggerEvalsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        self.skills, self.evals = t / "skills", t / "evals"
        for s in ("alpha", "beta"):
            (self.skills / s).mkdir(parents=True)
            (self.skills / s / "SKILL.md").write_text(f"---\nname: {s}\ndescription: x\n---\n")
        self.evals.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, skill, queries):
        (self.evals / f"{skill}.json").write_text(json.dumps(
            {"skill_name": skill, "trigger_queries": [{"query": q, "should_trigger": t} for q, t in queries]}))

    def run_evals(self, *extra):
        out = Path(self.tmp.name) / "report.json"
        env = dict(os.environ, CLAUDE_BIN=str(FAKE))
        p = subprocess.run([sys.executable, str(SCRIPT), "--skills-dir", str(self.skills), "--evals-dir",
                            str(self.evals), "--json", str(out), *extra], capture_output=True, text=True, env=env)
        return p, json.loads(out.read_text()) if out.exists() else None

    def test_scores_triggers_and_near_misses_from_one_run(self):
        shared = "please use:beta for this"          # positive for beta, near-miss for alpha
        self.write("alpha", [("do it use:alpha", True), (shared, False)])
        self.write("beta", [(shared, True), ("nothing here", True)])
        p, r = self.run_evals()
        self.assertEqual(r["queries"], 3)                     # shared query ran once
        self.assertEqual(r["per_skill"]["alpha"], {"trigger": "1/1", "false_trigger": "0/1"})
        self.assertEqual(r["per_skill"]["beta"], {"trigger": "1/2", "false_trigger": "0/0"})
        self.assertAlmostEqual(r["trigger_rate"], 0.667, places=3)
        self.assertEqual(p.returncode, 1, p.stdout)           # 67% < 80% default
        self.assertIn("FAIL beta (should load", p.stdout)

    def test_false_trigger_reported_and_threshold_passes(self):
        self.write("alpha", [("go use:alpha", True), ("wrong use:alpha", False)])
        p, r = self.run_evals("--min-rate", "0.5")
        self.assertEqual(r["false_trigger_rate"], 1.0)
        self.assertEqual(p.returncode, 0, p.stdout)
        self.assertIn("should NOT load", p.stdout)

    def test_paired_compare_fails_only_on_regression(self):
        base = Path(self.tmp.name) / "base-skills"
        for s in ("alpha", "beta"):
            (base / s).mkdir(parents=True)
            (base / s / "SKILL.md").write_text(f"---\nname: {s}\ndescription: x\n---\n")
        self.write("alpha", [("go use:alpha", True), ("miss", True)])            # 50% on both sides
        p, r = self.run_evals("--min-rate", "0", "--compare-skills-dir", str(base))
        self.assertEqual(p.returncode, 0, p.stdout)
        self.assertEqual(r["base"]["trigger_rate"], r["trigger_rate"])
        self.assertIn("base", p.stdout)
        # Head loses a skill the base still has: its query no longer triggers anything -> regression.
        import shutil
        shutil.rmtree(self.skills / "alpha")
        p, r = self.run_evals("--min-rate", "0", "--compare-skills-dir", str(base))
        self.assertEqual(p.returncode, 1, p.stdout)
        self.assertIn("below the base", p.stdout)


if __name__ == "__main__":
    unittest.main()
