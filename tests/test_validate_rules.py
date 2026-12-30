"""Validator rules from the token-budget review: budgets, script paths, metadata, evals."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import validate  # noqa: E402

OK_DESC = "Does a thing well. Use when the user needs the thing."


class DescriptionBudgetTest(unittest.TestCase):
    def test_short_description_with_trigger_is_clean(self):
        self.assertEqual(validate.description_problems("build-x", OK_DESC), ([], []))

    def test_over_350_warns_over_500_errors(self):
        errs, warns = validate.description_problems("build-x", OK_DESC + " x" * 160)
        self.assertEqual(errs, [])
        self.assertTrue(any("350" in w for w in warns))
        errs, _ = validate.description_problems("build-x", OK_DESC + " x" * 250)
        self.assertTrue(any("500" in e for e in errs))

    def test_stack_skills_warn_over_250(self):
        _, warns = validate.description_problems("stack-go", OK_DESC + " x" * 110)
        self.assertTrue(any("250" in w for w in warns))
        _, warns = validate.description_problems("build-x", OK_DESC + " x" * 110)
        self.assertEqual(warns, [])

    def test_angle_brackets_and_missing_trigger_are_errors(self):
        errs, _ = validate.description_problems("build-x", "Handles <thing>. Use when needed.")
        self.assertTrue(any("<" in e for e in errs))
        errs, _ = validate.description_problems("build-x", "Handles things.")
        self.assertTrue(any("Use when" in e for e in errs))


class ScriptPathTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        for p in ("skills/a/scripts/own.py", "skills/b/scripts/sib.sh", "scripts/validate.py"):
            (self.root / p).parent.mkdir(parents=True, exist_ok=True)
            (self.root / p).write_text("")
        self.skill = self.root / "skills" / "a"

    def tearDown(self):
        self.tmp.cleanup()

    def errs(self, text):
        return validate.script_path_errors(self.skill, text, self.root)

    def test_supported_forms_resolve(self):
        text = ("python3 scripts/own.py\nbash ../b/scripts/sib.sh\n"
                "python3 <factory_root>/scripts/validate.py\npython3 <skills-dir>/b/scripts/sib.sh\n")
        self.assertEqual(self.errs(text), [])

    def test_missing_and_ambiguous_paths_are_errors(self):
        self.assertTrue(any("missing.py" in e for e in self.errs("run scripts/missing.py")))
        self.assertTrue(any("ambiguous" in e for e in self.errs("run skills/b/scripts/sib.sh")))
        self.assertTrue(any("ambiguous" in e for e in self.errs("see b/scripts/sib.sh")))


class OtherRulesTest(unittest.TestCase):
    def test_reference_over_100_lines_needs_contents(self):
        long_ = "# Ref\n" + "line\n" * 120
        self.assertTrue(validate.reference_needs_toc(long_))
        self.assertFalse(validate.reference_needs_toc("# Ref\n## Contents\n- a\n" + "line\n" * 120))
        self.assertFalse(validate.reference_needs_toc("# Ref\n" + "line\n" * 50))

    def test_metadata_values_must_be_strings(self):
        self.assertEqual(validate.metadata_type_errors({"phase": "build", "next": "a, b"}), [])
        errs = validate.metadata_type_errors({"phase": "build", "next": ["a", "b"]})
        self.assertTrue(any("next" in e for e in errs))

    def test_meta_list_splits_comma_strings(self):
        from factory_lib import meta_list
        self.assertEqual(meta_list({"next": "a, b ,c"}, "next"), ["a", "b", "c"])
        self.assertEqual(meta_list({}, "next"), [])

    def test_eval_file_shape(self):
        good = {"skill_name": "a", "trigger_queries": [{"query": f"q{i}", "should_trigger": True} for i in range(3)]
                + [{"query": "n", "should_trigger": False}]}
        self.assertEqual(validate.eval_errors("a", good), [])
        self.assertTrue(validate.eval_errors("b", good))                       # wrong skill_name
        self.assertTrue(validate.eval_errors("a", dict(good, trigger_queries=good["trigger_queries"][:3])))

    def test_agent_preload_limit(self):
        self.assertEqual(validate.preload_errors(["a", "b"]), [])
        self.assertTrue(validate.preload_errors(["a", "b", "c"]))


class RepoBudgetTest(unittest.TestCase):
    def test_repo_listing_and_descriptions_within_budget(self):
        from factory_lib import read_md, skill_dirs
        total = 0
        for d in skill_dirs():
            desc = read_md(d / "SKILL.md")[0]["description"]
            total += len(d.name) + len(desc)
            self.assertLessEqual(len(desc), 500, d.name)
            self.assertNotRegex(desc, "[<>]", d.name)
        self.assertLessEqual(total, 8000)


if __name__ == "__main__":
    unittest.main()
