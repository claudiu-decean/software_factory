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
    def test_description_over_200_chars_is_rejected(self):
        errs = validate.description_errors("Does it. Use when asked. " + "x" * 200)
        self.assertTrue(any("max 200" in e for e in errs), errs)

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
        # #24 TC3: one limit for every skill: warn above 140, error above 200
        for name in ("build-x", "stack-x"):
            self.assertEqual(validate.description_warnings(name, desc(140)), [])
            self.assertIn("aim for 140", validate.description_warnings(name, desc(141))[0])
            self.assertEqual(validate.description_errors(desc(200)), [])
            self.assertEqual(validate.description_warnings(name, desc(201)), [])  # an error, not both
        self.assertIn("max 200", validate.description_errors(desc(201))[0])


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


class ListingDietTest(unittest.TestCase):
    """Issue #24: count what tools load (skills and commands), and keep agents, commands and bodies short."""

    # #24 TC1
    def test_listing_totals_count_commands(self):
        skills = {"build-x": "a" * 50, "stack-y": "b" * 30}
        totals = validate.listing_totals(skills, {"cmd": "c" * 20})
        self.assertEqual(totals["global"], len("build-x") + 50 + len("cmd") + 20)
        self.assertEqual(totals["worst_project"], totals["global"] + len("stack-y") + 30)

    # #24 TC2
    def test_global_over_5200_or_worst_over_8000_is_rejected(self):
        errs = validate.listing_errors({"build-x": "x" * 5000}, {"cmd": "y" * 300})
        self.assertTrue(any("global listing" in e and "5200" in e for e in errs), errs)
        errs = validate.listing_errors({"build-x": "x" * 100, **{f"stack-{i}": "y" * 1000 for i in range(8)}})
        self.assertTrue(any("worst project" in e for e in errs), errs)

    # #24 TC4
    def test_not_for_clause_only_for_overlap_skills(self):
        overlaps = [{"phrase": "flaky", "owner": "build-debugging", "other": "verify-testing-strategy"}]
        ok = {"verify-testing-strategy": "Audits. Use for QA. Not for a flaky test (use build-debugging)."}
        self.assertEqual(validate.not_for_errors(ok, overlaps), [])
        bad = {"ship-documentation": "Docs. Use for docs. Not for release notes (use ship-release-management)."}
        self.assertTrue(validate.not_for_errors(bad, overlaps))
        self.assertTrue(validate.not_for_errors({"ship-x": "Docs. Use for docs. not for notes (use y)."}, overlaps))
        self.assertEqual(validate.not_for_errors({"ship-x": "Cannot format logs. Use for logs."}, overlaps), [])

    # #24 TC5
    def test_agent_and_command_description_limits(self):
        self.assertEqual(validate.short_desc_issues("agent", "x" * 120), ([], []))
        self.assertTrue(validate.short_desc_issues("agent", "x" * 121)[1])
        self.assertTrue(validate.short_desc_issues("agent", "x" * 161)[0])
        self.assertEqual(validate.short_desc_issues("command", "x" * 60), ([], []))
        self.assertTrue(validate.short_desc_issues("command", "x" * 61)[1])
        self.assertTrue(validate.short_desc_issues("command", "x" * 91)[0])

    # #24 TC6
    def test_body_over_900_words_warns(self):
        self.assertEqual(validate.body_warnings("word " * 900), [])
        self.assertIn("900", validate.body_warnings("word " * 901)[0])

    # #24 TC10
    def test_github_flow_and_workflow_bodies_under_900_words_with_linked_references(self):
        for skill, refs in (("factory-github-flow", ("after-the-pr.md", "prerequisites.md")),
                            ("factory-workflow", ("tracks.md", "state-on-disk.md"))):
            _, body = read_md(ROOT / "skills" / skill / "SKILL.md")
            self.assertLessEqual(len(body.split()), 900, skill)
            for ref in refs:
                self.assertTrue((ROOT / "skills" / skill / "references" / ref).exists(), ref)
                self.assertIn(f"references/{ref}", body, f"{skill} must link {ref}")


class InstalledListingTest(unittest.TestCase):
    """#24 review: what install.sh reports, across a user and a project install."""

    def skill(self, base, name, front):
        d = base / ".claude/skills" / name
        d.mkdir(parents=True)
        (d / "SKILL.md").write_bytes(front)

    def test_dedupes_across_bases_counts_when_to_use_and_survives_bad_files(self):
        import tempfile
        from factory_lib import installed_listing
        with tempfile.TemporaryDirectory() as tmp:
            user, proj = Path(tmp) / "u", Path(tmp) / "p"
            self.skill(user, "shared", b"---\nname: shared\ndescription: abc\n---\n")
            self.skill(proj, "shared", b"---\nname: shared\ndescription: abcdefgh\n---\n")
            self.skill(proj, "extra", b"---\nname: extra\ndescription: d\nwhen_to_use: ww\n---\n")
            self.skill(proj, "broken", b"\xff\xfe not utf-8")
            (proj / ".claude/commands").mkdir(parents=True)
            (proj / ".claude/commands/go.md").write_text("---\ndescription: run\n---\nbody\n")
            expected = (len("shared") + 3) + (len("extra") + len("d ww")) + len("broken") + (len("go") + 3)
            self.assertEqual(installed_listing(user, proj), expected)
            self.assertEqual(installed_listing(Path(tmp) / "missing"), 0)


class ValidatorRobustnessTest(unittest.TestCase):
    def test_summary_survives_a_skill_without_frontmatter(self):   # #24 review 2
        import shutil, subprocess, tempfile
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "repo"
            shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns(".git", "dist", ".claude"))
            (copy / "skills/build-debugging/SKILL.md").write_text("no frontmatter\n")
            res = subprocess.run([sys.executable, str(copy / "scripts/validate.py")], capture_output=True, text=True)
            self.assertEqual(res.returncode, 1)
            self.assertNotIn("Traceback", res.stderr)
            self.assertIn("listing:", res.stdout)


class RepoListingTest(unittest.TestCase):
    # #24 TC7
    def test_repo_descriptions_and_listing_within_limits(self):
        descs = descriptions()
        for name, desc in descs.items():
            self.assertEqual(validate.description_warnings(name, desc), [], name)
        self.assertEqual(validate.not_for_errors(descs, validate.load_overlaps()), [])
        for kind, folder in (("agent", ROOT / "agents"), ("command", ROOT / "commands")):
            for md in sorted(folder.glob("*.md")):
                self.assertEqual(validate.short_desc_issues(kind, read_md(md)[0]["description"]), ([], []), md.name)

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
