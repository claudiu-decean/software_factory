"""Skill listing budget (issue #10, S1): description limits and overlapping triggers."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import validate  # noqa: E402
from factory_lib import read_md, skill_dirs  # noqa: E402

OK = "Does a thing. Use when the user asks."


def descriptions():
    return {d.name: read_md(d / "SKILL.md")[0]["description"] for d in skill_dirs()}


class DescriptionRulesTest(unittest.TestCase):
    # TC1
    def test_description_over_500_chars_is_rejected(self):
        errs = validate.description_errors("Does it. Use when asked. " + "x" * 500)
        self.assertTrue(any("max 500" in e for e in errs), errs)

    # TC2
    def test_description_needs_use_when_or_use_for(self):
        self.assertTrue(validate.description_errors("Does it. Use before release."))
        self.assertEqual(validate.description_errors("Does it. Use for releases."), [])
        self.assertEqual(validate.description_errors(OK), [])

    # TC3
    def test_angle_brackets_are_rejected(self):
        errs = validate.description_errors("Writes docs/specs/<id>/. Use when asked.")
        self.assertTrue(any("<" in e for e in errs), errs)

    # TC4
    def test_listing_total_over_budget_is_rejected(self):
        big = {f"s{i}": "x" * 400 + " Use when." for i in range(25)}
        errs = validate.listing_errors(big)
        self.assertTrue(any("8000" in e for e in errs), errs)
        self.assertEqual(validate.listing_errors({"a": OK}), [])


class TailoredListingTest(unittest.TestCase):
    # TC20 (#22)
    def test_global_and_worst_project_listing_within_budget(self):
        descs = descriptions()
        totals = validate.listing_totals(descs)
        stack = sum(len(n) + len(d) for n, d in descs.items() if n.startswith("stack-"))
        self.assertEqual(totals["global"] + stack, totals["worst_project"])
        self.assertEqual(validate.listing_errors(descs), [])
        big = {"build-x": "x" * 3000 + " Use when.", **{f"stack-s{i}": "y" * 900 + " Use when." for i in range(6)}}
        errs = validate.listing_errors(big)
        self.assertTrue(any("worst project" in e for e in errs), errs)
        self.assertFalse(any("global listing" in e for e in errs), errs)


class DescriptionLimitTest(unittest.TestCase):
    # TC58
    def test_description_warning_and_error_limits(self):
        def desc(n):
            return "Use when " + "x" * (n - len("Use when "))
        for name, limit in (("build-x", 350), ("stack-x", 250)):
            self.assertEqual(validate.description_warnings(name, desc(limit)), [])
            self.assertIn(f"aim for {limit}", validate.description_warnings(name, desc(limit + 1))[0])
            self.assertEqual(validate.description_errors(desc(500)), [])
            self.assertEqual(validate.description_warnings(name, desc(501)), [])  # an error, not both
        self.assertIn("max 500", validate.description_errors(desc(501))[0])


class OverlapRulesTest(unittest.TestCase):
    PAIR = [{"phrase": "test plan", "owner": "define-test-plan", "other": "verify-testing-strategy"}]

    def check(self, descs):
        return validate.overlap_errors(descs, self.PAIR)

    # TC5
    def test_owner_must_claim_phrase_and_other_must_point_to_owner(self):
        good = {
            "define-test-plan": "Writes test plans. Use for \"test plan\".",
            "verify-testing-strategy": "Audits strategy. Use for \"strategy\". "
                                       "Not for a feature's test plan (use define-test-plan).",
        }
        self.assertEqual(self.check(good), [])
        self.assertTrue(self.check(dict(good, **{"define-test-plan": "Writes cases. Use for cases."})))
        self.assertTrue(self.check(dict(good, **{"verify-testing-strategy": "Audits. Use for QA."})))

    # TC6
    def test_phrase_claimed_by_a_second_skill_is_rejected(self):
        descs = {
            "define-test-plan": "Use for \"test plan\".",
            "verify-testing-strategy": "Use for a test plan. Not for x (use define-test-plan).",
            "stack-go": "Go. Use for the test plan of Go code.",
        }
        errs = self.check(descs)
        self.assertTrue(any("verify-testing-strategy" in e for e in errs), errs)
        self.assertTrue(any("stack-go" in e for e in errs), errs)

    # TC7
    def test_phrase_inside_a_skill_name_does_not_count(self):
        pair = [{"phrase": "spec", "owner": "define-requirements-spec", "other": "factory-workflow"}]
        descs = {
            "define-requirements-spec": "Use for \"spec\".",
            "factory-workflow": "Keeps docs/specs. Use when unsure. Not for x (use define-requirements-spec).",
        }
        self.assertEqual(validate.overlap_errors(descs, pair), [])


class RepoListingTest(unittest.TestCase):
    # TC8
    def test_repo_listing_meets_budget(self):
        descs = descriptions()
        self.assertEqual(validate.listing_errors(descs), [])
        for name, desc in descs.items():
            self.assertEqual(validate.description_errors(desc), [], name)

    # TC9
    def test_repo_overlaps_each_have_one_owner(self):
        self.assertGreaterEqual(len(validate.load_overlaps()), 10)
        self.assertEqual(validate.overlap_errors(descriptions(), validate.load_overlaps()), [])


if __name__ == "__main__":
    unittest.main()
