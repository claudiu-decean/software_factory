"""Correct and portable instructions (issue #10, S3): script paths, no editors, string metadata, docs."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import validate  # noqa: E402
from factory_lib import meta_list, read_md, skill_dirs  # noqa: E402

FLOW = ROOT / "skills/factory-github-flow"
NEW = ROOT / "skills/factory-new-project"


class ScriptPathTest(unittest.TestCase):
    # TC19
    def test_skill_relative_and_sibling_paths_resolve(self):
        text = "Run `python3 scripts/gh_flow.py` or `../factory-new-project/scripts/scaffold.py`."
        self.assertEqual(validate.script_path_errors(FLOW, text), [])

    # TC20
    def test_unresolved_or_repo_root_paths_are_rejected(self):
        for bad in ("python3 scripts/validate.py", "factory-new-project/scripts/github_setup.sh",
                    "python3 skills/factory-github-flow/scripts/gh_flow.py", "scripts/missing.py"):
            self.assertTrue(validate.script_path_errors(FLOW, bad), bad)

    # TC21
    def test_placeholder_rooted_paths_resolve_against_the_factory(self):
        ok = ("<factory_root>/scripts/install.sh --global "
              "<worktree>/skills/factory-new-project/scripts/scaffold.py "
              "<skills-dir>/meta-stack-skill/scripts/stack_coverage.py")
        self.assertEqual(validate.script_path_errors(NEW, ok), [])
        self.assertTrue(validate.script_path_errors(NEW, "<factory_root>/scripts/nope.sh"))
        self.assertTrue(validate.script_path_errors(NEW, "<project>/scripts/run.sh"))

    # TC22
    def test_bare_names_urls_and_code_fences_of_other_files_are_ignored(self):
        text = "When gh_flow.py reports it, see https://x.org/scripts/a.py."
        self.assertEqual(validate.script_path_errors(FLOW, text), [])

    # TC23
    def test_repo_skills_have_no_broken_script_paths(self):
        for d in skill_dirs():
            text = (d / "SKILL.md").read_text(encoding="utf-8")
            self.assertEqual(validate.script_path_errors(d, text), [], d.name)


class NoInteractiveStepTest(unittest.TestCase):
    # TC24
    def test_no_skill_needs_an_interactive_editor(self):
        editor = re.compile(r"\$EDITOR|\$VISUAL|(?<![\w-])(vim?|nano|emacs) [\w<./-]")
        for d in skill_dirs():
            for md in [d / "SKILL.md", *d.rglob("references/*.md")]:
                self.assertIsNone(editor.search(md.read_text(encoding="utf-8")), md)


class StringMetadataTest(unittest.TestCase):
    # TC25
    def test_list_metadata_is_rejected(self):
        errs = validate.metadata_errors({"phase": "build", "version": "1.0.0", "next": ["a", "b"]})
        self.assertTrue(any("metadata.next must be a string" in e for e in errs), errs)
        self.assertEqual(validate.metadata_errors({"phase": "build", "next": "a, b"}), [])

    # TC26
    def test_meta_list_splits_strings_on_commas(self):
        self.assertEqual(meta_list("a, b,c"), ["a", "b", "c"])
        self.assertEqual(meta_list(""), [])
        self.assertEqual(meta_list(None), [])

    # TC31
    def test_unquoted_dates_numbers_and_booleans_are_rejected(self):
        text = "---\nname: x\nmetadata:\n  verified: 2026-12-30\n  version: 1.0.0\n  gpu: true\n  n: 3\n---\n"
        errs = validate.yaml_type_errors(text)
        self.assertEqual(sorted(e.split()[0] for e in errs), ["metadata.gpu", "metadata.n", "metadata.verified"])
        self.assertEqual(validate.yaml_type_errors('---\nmetadata:\n  verified: "2026-12-30"\n---\n'), [])

    # TC27
    def test_repo_metadata_values_are_strings_and_still_read(self):
        for d in skill_dirs():
            meta = read_md(d / "SKILL.md")[0]["metadata"]
            for key, value in meta.items():
                self.assertIsInstance(value, str, f"{d.name}: metadata.{key}")
        fm = read_md(ROOT / "skills/stack-python-pytorch/SKILL.md")[0]
        self.assertTrue(all(s.startswith("https://") for s in meta_list(fm["metadata"]["sources"])))

    # TC28
    def test_stack_sources_as_a_string_pass(self):
        errs = validate.stack_meta_errors("stack-python", {"phase": "stack", "stack": "python",
                                                           "verified": "2026-12-30",
                                                           "sources": "https://docs.python.org/3/"})
        self.assertEqual(errs, [])
        bad = validate.stack_meta_errors("stack-python", {"phase": "stack", "stack": "python",
                                                          "verified": "2026-12-30",
                                                          "sources": "https://a.org, http://b.org"})
        self.assertTrue(any("https" in e for e in bad), bad)


class DocsTest(unittest.TestCase):
    # TC29
    def test_compatibility_covers_codex_names_only_and_copilot_duplicates(self):
        text = (ROOT / "docs/compatibility.md").read_text(encoding="utf-8")
        self.assertIn("omit_skill_descriptions", text)
        self.assertIn("8,000", text)
        self.assertIn("listed twice", text)
        self.assertIn("https://learn.chatgpt.com/docs/build-skills", text)

    # TC30
    def test_agents_md_template_names_workflow_and_stack_skills(self):
        text = (NEW / "templates/common/AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("factory-workflow", text)
        self.assertIn("stack-{{stack}}", text)


if __name__ == "__main__":
    unittest.main()
