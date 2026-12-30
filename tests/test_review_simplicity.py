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
        for term in ("Speculative generality", "One-off", "Defensive code",
                     "dependencies", "Unrelated changes", "Diff size"):
            self.assertIn(term, self.skill)

    def test_severity_and_rules(self):
        self.assertIn("simpler version", self.skill)
        rubric = self.skill[self.skill.index("## Severity rubric"):]
        self.assertIn("unneeded public API, dependency", rubric)
        self.assertIn("Prefer simple", self.skill)
        self.assertIn("Scope checked", self.skill)

    def test_template_has_scope_line(self):
        self.assertIn("**Scope:**", (REVIEW / "templates" / "review.md").read_text())

    def test_implementer_rule(self):
        tdd = (ROOT / "skills" / "build-implement-tdd" / "SKILL.md").read_text()
        self.assertIn("Change only what the task needs", tdd)

    def test_evals(self):
        ev = json.loads((ROOT / "evals" / "verify-code-review.json").read_text())
        self.assertIn("Is this PR over-engineered?", ev["should_trigger"])
        self.assertIn({"prompt": "Simplify this module's code.", "expect": "build-refactoring"},
                      ev["should_not_trigger"])


if __name__ == "__main__":
    unittest.main()
