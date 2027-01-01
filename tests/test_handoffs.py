"""Each step names the next one, so a short "ok" from the user keeps the agent in the flow (spec 27)."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from factory_lib import read_md  # noqa: E402

TEMPLATES = ("skills/factory-bootstrap/templates/AGENTS.md", "skills/factory-new-project/templates/common/AGENTS.md")


def flat(text):
    return " ".join(text.split())


def skill(name):
    return read_md(ROOT / "skills" / name / "SKILL.md")[1]


def handoff(name):
    """The hand-off step of a skill: from its marker to the next blank line, list item or heading."""
    return flat(re.split(r"\n\s*\n|\n#|\n\d+\. ", skill(name).split("**Hand off.**")[1])[0])


class HandoffTest(unittest.TestCase):
    def has(self, text, *needles):
        for needle in needles:
            self.assertIn(needle, text)

    # TC1
    def test_plan_command_checks_spec_and_names_every_phase_in_order(self):
        body = flat((ROOT / "commands/plan.md").read_text())
        steps = ["approved spec. If not, stop", "/spec", "factory-github-flow `issue`", "define-architecture-design",
                 "define-test-plan", "define-task-breakdown", "factory-github-flow `branch`", "build-implement-tdd",
                 'even a plain "ok", means: continue there']
        found = [body.find(s) for s in steps]
        self.assertNotIn(-1, found, dict(zip(steps, found)))
        self.assertEqual(found, sorted(found))
        # It posts the spec to GitHub, so the listing must say so.
        self.assertIn("issue", read_md(ROOT / "commands/plan.md")[0]["description"])

    # TC2
    def test_task_breakdown_hands_off_to_issue_branch_and_build(self):
        self.has(handoff("define-task-breakdown"), '"ok"', "factory-github-flow (`issue` if there is none yet, then `branch`)",
                 "build-implement-tdd", "say which and why")

    def test_build_hands_off_only_for_a_whole_spec(self):
        step = handoff("build-implement-tdd")
        self.has(step, "a whole spec", "factory-github-flow", "agent review", "offline", "say which and why",
                 "For one delegated task or a small request, stop here: report, and offer the PR")

    def test_skill_authoring_hands_off_to_the_pr_and_its_review(self):
        self.has(handoff("meta-skill-authoring"), "factory-github-flow", "agent review", '"ok"')
        self.assertIn("a separate agent's review posted", skill("meta-skill-authoring").split("## Definition of done")[1])

    def test_auto_merge_needs_a_question_when_no_approval_is_required(self):
        step = flat(skill("factory-github-flow").split("4. Turn on auto-merge")[1].split("- **Agents never approve.**")[0])
        self.assertIn('If the repo requires no approval, this merges: ask the user first. A plain "ok" to the PR is not enough', step)

    # TC3
    def test_agents_md_and_templates_have_the_flow_rules(self):
        for path in ("AGENTS.md", *TEMPLATES):
            with self.subTest(path):
                self.has(flat((ROOT / path).read_text()), "factory-workflow",
                         "On GitHub, open PRs for a spec or an issue with `factory-github-flow`, not with `gh pr create`",
                         "For a chore without an issue, follow `ship-git-workflow`", "a separate agent reviews every PR before the merge",
                         "If you skip a step, say so")

    def test_this_repo_asks_for_the_agent_review_itself(self):
        self.assertIn("This file is the user's request for it, so do not ask again", flat((ROOT / "AGENTS.md").read_text()))

    def test_chore_without_an_issue_has_a_way_to_open_its_pr(self):
        text = flat(skill("ship-git-workflow"))
        self.assertIn("For a small chore without an issue, run `gh pr create`", text)
        self.assertIn("step 4 of factory-github-flow (the agent review) still applies", text)
        self.assertIn("issues created before tasks", flat(skill("factory-github-flow")))

    def test_templates_state_repo_policy_not_a_request_of_the_user(self):
        for path in TEMPLATES:
            text = flat((ROOT / path).read_text())
            self.assertNotIn("the user's request for it", text)
            self.assertIn("unless the user says otherwise", text)
        self.assertIn("agent review", flat(skill("factory-bootstrap")))

    def test_first_pr_of_a_new_repo_is_exempt_in_its_own_words(self):
        setup = (ROOT / "skills/factory-new-project/scripts/github_setup.sh").read_text()
        self.assertNotIn("gh pr create --fill", setup)


if __name__ == "__main__":
    unittest.main()
