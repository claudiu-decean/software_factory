"""Each step names the next one, so a short "ok" from the user keeps the agent in the flow (spec 27)."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from factory_lib import read_md  # noqa: E402


def flat(text):
    return " ".join(text.split())


class HandoffTest(unittest.TestCase):
    # TC1
    def test_plan_command_checks_spec_and_names_every_phase_in_order(self):
        body = flat((ROOT / "commands/plan.md").read_text())
        steps = ["approved spec", "/spec", "factory-github-flow `issue`", "define-architecture-design",
                 "define-test-plan", "define-task-breakdown", "factory-github-flow `branch`", "build-implement-tdd"]
        found = [body.find(s) for s in steps]
        self.assertNotIn(-1, found, dict(zip(steps, found)))
        self.assertEqual(found, sorted(found))

    # TC2
    def test_handoff_step_names_an_existing_skill(self):
        for name, target in (("define-task-breakdown", "factory-github-flow"),
                             ("build-implement-tdd", "factory-github-flow"),
                             ("meta-skill-authoring", "factory-github-flow")):
            body = read_md(ROOT / "skills" / name / "SKILL.md")[1]
            self.assertIn("**Hand off.**", body, name)
            step = flat(re.split(r"\n\s*\n|\n#", body.split("**Hand off.**")[1])[0])
            self.assertIn(target, step, name)
            self.assertIn('"ok"', step, name)
            self.assertTrue((ROOT / "skills" / target / "SKILL.md").is_file())

    def test_build_handoff_does_not_read_ok_as_permission_to_merge(self):
        body = flat(read_md(ROOT / "skills/build-implement-tdd/SKILL.md")[1])
        self.assertIn('A plain "ok" covers the PR and the review, not the merge', body)

    # TC3
    def test_agents_md_and_templates_have_the_flow_rules(self):
        for path in ("AGENTS.md", "skills/factory-bootstrap/templates/AGENTS.md",
                     "skills/factory-new-project/templates/common/AGENTS.md"):
            text = flat((ROOT / path).read_text())
            for needle in ("factory-workflow", "factory-github-flow", "never with `gh pr create`",
                           "separate reviewer agent", "this file is the user's request for it"):
                self.assertIn(needle, text, path)


if __name__ == "__main__":
    unittest.main()
