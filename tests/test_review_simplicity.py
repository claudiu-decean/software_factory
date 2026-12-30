"""Content checks for the code review simplicity rules (spec 20)."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REVIEW = ROOT / "skills" / "verify-code-review"


class ReviewSimplicityTest(unittest.TestCase):
    def setUp(self):
        self.skill = (REVIEW / "SKILL.md").read_text()

    def test_simplicity_check_follows_tests(self):
        tests = self.skill.index("**Tests**")
        simple = self.skill.index("**Simplicity and scope**")
        security = self.skill.index("**Security**")
        self.assertLess(tests, simple)
        self.assertLess(simple, security)
        section = self.skill[simple:security].lower()
        for term in ("speculative", "helper", "defensive", "dependenc",
                     "unrelated", "diff size", "simpler version"):
            self.assertIn(term, section)

    def test_severity_and_rules(self):
        rubric = self.skill[self.skill.index("## Severity rubric"):]
        self.assertIn("unneeded public API, dependency", rubric)
        self.assertIn("Prefer simple", self.skill)
        self.assertIn("Scope checked", self.skill)

    def test_template_has_intent_fit_line(self):
        self.assertIn("**Intent fit:**", (REVIEW / "templates" / "review.md").read_text())

    def test_implementer_rule(self):
        tdd = (ROOT / "skills" / "build-implement-tdd" / "SKILL.md").read_text()
        self.assertIn("Change only what the task needs", tdd)

    def test_evals(self):
        ev = json.loads((ROOT / "evals" / "verify-code-review.json").read_text())
        self.assertIn("Is this PR over-engineered?", ev["should_trigger"])
        near = {(c["prompt"], c.get("expect")) for c in ev["should_not_trigger"]}
        self.assertIn(("Simplify this module's code.", "build-refactoring"), near)


if __name__ == "__main__":
    unittest.main()
