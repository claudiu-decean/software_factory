"""Stack tailoring (issue #22): detection table, stack_tailor.py, and the skill text that uses it."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import validate  # noqa: E402

MARKERS = ROOT / "skills/meta-stack-skill/references/stack-markers.json"
TAILOR = ROOT / "skills/factory-bootstrap/scripts/stack_tailor.py"
STACKS = ("stack-python", "stack-python-pytorch", "stack-go", "stack-typescript-node")


def fake_factory(base: Path, skills=STACKS) -> Path:
    """A factory with a few stack skills (one file each, two for pytorch) and the real markers table."""
    f = base / "factory"
    for s in skills:
        (f / "skills" / s).mkdir(parents=True)
        (f / "skills" / s / "SKILL.md").write_text(f"---\nname: {s}\n---\n# {s}\n")
    (f / "skills/stack-python-pytorch/references").mkdir(exist_ok=True)
    (f / "skills/stack-python-pytorch/references/serving.md").write_text("serving\n")
    refs = f / "skills/meta-stack-skill/references"
    refs.mkdir(parents=True)
    table = {k: v for k, v in json.loads(MARKERS.read_text()).items() if k.startswith("_") or k in skills}
    (refs / "stack-markers.json").write_text(json.dumps(table))
    (f / "scripts").mkdir()
    (f / "scripts/validate.py").write_text("")
    return f


class TailorCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name).resolve()
        self.home = self.base / "home"
        self.home.mkdir()
        self.factory = fake_factory(self.base)
        self.repo = self.base / "repo"
        self.repo.mkdir()
        self.env = {k: v for k, v in os.environ.items() if k != "SOFTWARE_FACTORY_ROOT"}
        self.env.update(HOME=str(self.home), SOFTWARE_FACTORY_ROOT=str(self.factory))

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, rel, text=""):
        p = self.repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
        return p

    def run_tailor(self, *args, code=0, script=TAILOR, env=None):
        res = subprocess.run([sys.executable, str(script), *args, "--project", str(self.repo)],
                             capture_output=True, text=True, env=dict(self.env, **(env or {})), cwd=self.base)
        self.assertEqual(res.returncode, code, res.stdout + res.stderr)
        self.assertEqual(len(res.stdout.strip().splitlines()), 1, res.stdout)
        return json.loads(res.stdout)

    def skills(self):
        return {s["skill"]: s["evidence"] for s in self.run_tailor("detect")["stacks"]}

    def manifest(self):
        return json.loads((self.repo / ".factory-stacks.json").read_text())


class DetectTest(TailorCase):
    # TC3
    def test_detect_maps_each_marker_to_its_skill_with_evidence(self):
        self.write("pyproject.toml", "[project]\nname = 'x'\n")
        self.write("web/package.json", "{}")
        self.assertEqual(self.skills(), {"stack-python": ["pyproject.toml"],
                                         "stack-typescript-node": ["web/package.json"]})

    # TC4
    def test_detect_skips_vendored_build_tailored_and_outside_symlinks(self):
        self.write("node_modules/x/package.json", "{}")
        self.write(".venv/lib/pyproject.toml")
        self.write("build/go.mod")
        self.write(".claude/skills/stack-go/go.mod")
        self.write("a/b/c/d/e/go.mod")                       # deeper than 4 levels
        outside = self.base / "elsewhere"
        outside.mkdir()
        (outside / "Cargo.toml").write_text("")
        (self.repo / "Cargo.toml").symlink_to(outside / "Cargo.toml")
        self.assertEqual(self.skills(), {})

    # TC5
    def test_torch_dependency_adds_pytorch_and_python_but_torchvision_does_not(self):
        self.write("requirements.txt", "numpy\ntorchvision==0.20\npytorch-lightning\n")
        self.assertEqual(set(self.skills()), {"stack-python"})
        self.write("requirements.txt", "numpy\ntorch>=2.5\n")
        got = self.skills()
        self.assertEqual(set(got), {"stack-python", "stack-python-pytorch"})
        self.assertEqual(got["stack-python-pytorch"], ["requirements.txt"])

    # TC6
    def test_detect_monorepo_reports_every_stack(self):
        self.write("services/api/pyproject.toml", 'dependencies = ["torch"]\n')
        self.write("services/gateway/go.mod", "module x\n")
        self.assertEqual(set(self.skills()), {"stack-python", "stack-python-pytorch", "stack-go"})

    # TC26
    def test_stack_tailor_works_through_symlinked_install(self):
        dst = self.home / ".claude/skills"
        dst.mkdir(parents=True)
        for s in ("factory-bootstrap", "meta-stack-skill"):
            (dst / s).symlink_to(ROOT / "skills" / s)
        self.write("go.mod")
        env = {k: v for k, v in self.env.items() if k != "SOFTWARE_FACTORY_ROOT"}
        res = subprocess.run([sys.executable, str(dst / "factory-bootstrap/scripts/stack_tailor.py"), "detect",
                              "--project", str(self.repo)], capture_output=True, text=True, env=env, cwd=self.base)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual([s["skill"] for s in json.loads(res.stdout)["stacks"]], ["stack-go"])


class ApplyTest(TailorCase):
    # TC7
    def test_apply_copies_wanted_skills_and_writes_manifest(self):
        self.write("requirements.txt", "torch\n")
        out = self.run_tailor("apply")
        self.assertEqual(sorted(out["added"]), ["stack-python", "stack-python-pytorch"])
        for d in (".claude/skills", ".agents/skills"):
            self.assertTrue((self.repo / d / "stack-python-pytorch/references/serving.md").exists())
        m = self.manifest()
        self.assertEqual(m["version"], 1)
        self.assertEqual(sorted(m["skills"]), ["stack-python", "stack-python-pytorch"])
        self.assertTrue(m["skills"]["stack-python"]["source_hash"].startswith("sha256:"))
        self.assertEqual(m["skills"]["stack-python"]["evidence"], ["requirements.txt"])
        self.assertEqual(self.run_tailor("check")["in_sync"], True)

    # TC8
    def test_apply_tools_auto_uses_existing_folders_and_stores_choice(self):
        (self.repo / ".claude/skills").mkdir(parents=True)
        self.write("go.mod")
        self.run_tailor("apply")
        self.assertTrue((self.repo / ".claude/skills/stack-go").is_dir())
        self.assertFalse((self.repo / ".agents").exists())
        self.assertEqual(self.manifest()["tools"], ["claude"])
        self.write("Cargo.toml")  # unknown to the fake factory: ignored, choice kept
        self.run_tailor("apply")
        self.assertEqual(self.manifest()["tools"], ["claude"])

    # TC9
    def test_include_exclude_override_detection_and_framework_pulls_language(self):
        self.write("go.mod")
        self.write("package.json", "{}")
        self.write(".factory-stacks.json", json.dumps({"version": 1, "include": ["stack-python-pytorch"],
                                                       "exclude": ["stack-typescript-node"], "skills": {}}))
        out = self.run_tailor("apply")
        self.assertEqual(sorted(out["added"]), ["stack-go", "stack-python", "stack-python-pytorch"])
        self.assertEqual(self.manifest()["skills"]["stack-python-pytorch"]["evidence"], ["include"])

    # TC10
    def test_apply_dry_run_writes_nothing_and_bad_names_are_refused(self):
        self.write("go.mod")
        out = self.run_tailor("apply", "--dry-run")
        self.assertEqual(out["added"], ["stack-go"])
        self.assertEqual(sorted(p.name for p in self.repo.iterdir()), ["go.mod"])
        self.write(".factory-stacks.json", json.dumps({"version": 1, "include": ["../../evil"], "skills": {}}))
        res = subprocess.run([sys.executable, str(TAILOR), "apply", "--project", str(self.repo)],
                             capture_output=True, text=True, env=self.env, cwd=self.base)
        self.assertEqual(res.returncode, 2)
        self.assertIn("invalid skill name", res.stderr)
        self.assertFalse((self.repo / ".claude").exists())


class CheckTest(TailorCase):
    # TC11
    def test_check_exit_codes_and_one_json_line(self):
        self.write("go.mod")
        out = self.run_tailor("check", code=1)
        self.assertEqual(out["missing"], ["stack-go"])
        self.assertFalse(out["in_sync"])
        self.assertIn("apply", out["action"])
        for key in ("wanted", "unneeded", "stale", "modified", "untracked"):
            self.assertIn(key, out)
        self.run_tailor("apply")
        self.assertEqual(self.run_tailor("check")["action"], "none")

    # TC12
    def test_check_reports_added_go_missing_and_dropped_torch_unneeded(self):
        self.write("requirements.txt", "torch\n")
        self.run_tailor("apply")
        self.write("requirements.txt", "numpy\n")
        self.write("cmd/go.mod")
        out = self.run_tailor("check", code=1)
        self.assertEqual(out["missing"], ["stack-go"])
        self.assertEqual(out["unneeded"], ["stack-python-pytorch"])

    # TC25
    def test_check_on_10k_file_repo_under_one_second(self):
        self.write("pyproject.toml")
        for i in range(100):
            d = self.repo / "src" / f"m{i}"
            d.mkdir(parents=True)
            for j in range(100):
                (d / f"f{j}.py").write_text("")
        self.run_tailor("apply")
        start = time.monotonic()
        empty = self.base / "empty"
        empty.mkdir()
        subprocess.run([sys.executable, str(TAILOR), "detect", "--project", str(empty)], env=self.env,
                       capture_output=True, check=True)
        baseline = time.monotonic() - start
        start = time.monotonic()
        self.run_tailor("check")
        self.assertLess(time.monotonic() - start - baseline, 1.0)


class DriftApplyTest(TailorCase):
    def factory_edit(self, skill, text="updated\n"):
        (self.factory / "skills" / skill / "SKILL.md").write_text(text)

    # TC13
    def test_apply_refreshes_stale_and_removes_unneeded_it_created(self):
        self.write("requirements.txt", "torch\n")
        self.run_tailor("apply")
        self.factory_edit("stack-python")
        self.assertEqual(self.run_tailor("check", code=1)["stale"], ["stack-python"])
        self.write("requirements.txt", "numpy\n")
        out = self.run_tailor("apply")
        self.assertEqual(out["updated"], ["stack-python"])
        self.assertEqual(out["removed"], ["stack-python-pytorch"])
        self.assertEqual((self.repo / ".claude/skills/stack-python/SKILL.md").read_text(), "updated\n")
        self.assertFalse((self.repo / ".agents/skills/stack-python-pytorch").exists())
        self.assertEqual(sorted(self.manifest()["skills"]), ["stack-python"])
        self.assertTrue(self.run_tailor("check")["in_sync"])

    # TC14
    def test_apply_keeps_modified_copies_and_no_prune_keeps_unneeded(self):
        self.write("requirements.txt", "torch\n")
        self.run_tailor("apply")
        edited = self.repo / ".claude/skills/stack-python-pytorch/SKILL.md"
        edited.write_text("local notes\n")
        self.factory_edit("stack-python-pytorch")
        self.write("requirements.txt", "numpy\n")
        # an edited copy needs a person, not apply, so it is not drift (PR #23 review)
        self.assertEqual(self.run_tailor("check")["modified"], ["stack-python-pytorch"])
        out = self.run_tailor("apply")
        self.assertEqual(out["kept_modified"], ["stack-python-pytorch"])
        self.assertEqual(edited.read_text(), "local notes\n")
        self.write("go.mod")
        self.write("requirements.txt", "")
        (self.repo / "requirements.txt").unlink()
        out = self.run_tailor("apply", "--no-prune")
        self.assertEqual(out["removed"], [])
        self.assertTrue((self.repo / ".claude/skills/stack-python").is_dir())

    # TC15
    def test_untracked_identical_copy_is_adopted_and_differing_is_reported(self):
        self.write("go.mod")
        self.write("package.json", "{}")
        for d in (".claude/skills", ".agents/skills"):
            shutil.copytree(self.factory / "skills/stack-go", self.repo / d / "stack-go")
            shutil.copytree(self.factory / "skills/stack-typescript-node", self.repo / d / "stack-typescript-node")
            (self.repo / d / "stack-typescript-node/SKILL.md").write_text("old copy\n")
        out = self.run_tailor("check", code=1)
        self.assertEqual(out["untracked"], ["stack-go"])
        self.assertEqual(out["modified"], ["stack-typescript-node"])
        out = self.run_tailor("apply")
        self.assertEqual(out["adopted"], ["stack-go"])
        self.assertEqual(out["kept_modified"], ["stack-typescript-node"])
        self.assertTrue(self.run_tailor("check")["action"].startswith("ask the user"))  # #24 AC5.2
        self.assertEqual((self.repo / ".claude/skills/stack-typescript-node/SKILL.md").read_text(), "old copy\n")
        self.assertIn("stack-go", self.manifest()["skills"])


class MarkersTableTest(unittest.TestCase):
    TABLE = {"stack-python": {"files": ["pyproject.toml"]},
             "stack-python-pytorch": {"requires": "stack-python", "dependency": "torch",
                                      "dependency_files": ["pyproject.toml"]}}

    # TC1
    def test_stack_skill_without_marker_entry_is_rejected(self):
        errs = validate.marker_errors({"stack-python", "stack-python-pytorch", "stack-go"}, self.TABLE)
        self.assertTrue(any("stack-go" in e and "no entry" in e for e in errs), errs)
        self.assertEqual(validate.marker_errors({"stack-python", "stack-python-pytorch"}, self.TABLE), [])

    # TC2
    def test_marker_entry_without_skill_or_bad_requires_is_rejected(self):
        table = dict(self.TABLE, **{"stack-elixir": {"files": ["mix.exs"]},
                                    "stack-go": {"requires": "stack-golang", "files": ["go.mod"]},
                                    "stack-rust": {}})
        errs = validate.marker_errors({"stack-python", "stack-python-pytorch", "stack-go", "stack-rust"}, table)
        self.assertTrue(any("stack-elixir" in e and "no skill" in e for e in errs), errs)
        self.assertTrue(any("stack-golang" in e for e in errs), errs)
        self.assertTrue(any("stack-rust" in e and "files" in e for e in errs), errs)

    def test_repo_table_matches_stack_skills(self):
        names = {d.name for d in (ROOT / "skills").iterdir() if d.name.startswith("stack-")}
        self.assertEqual(validate.marker_errors(names, json.loads(MARKERS.read_text())), [])


class ReviewRegressionTest(TailorCase):
    """Findings from the PR #23 review: check must only report drift that apply can fix."""

    def old_project_install(self, skills=STACKS):
        for d in (".claude/skills", ".agents/skills"):
            for s in skills:
                shutil.copytree(self.factory / "skills" / s, self.repo / d / s)

    def test_unwanted_untracked_factory_copies_are_pruned(self):
        self.write("go.mod")
        self.old_project_install()
        out = self.run_tailor("check", code=1)
        self.assertEqual(out["unneeded"], ["stack-python", "stack-python-pytorch", "stack-typescript-node"])
        self.assertEqual(out["untracked"], ["stack-go"])
        out = self.run_tailor("apply")
        self.assertEqual(out["removed"], ["stack-python", "stack-python-pytorch", "stack-typescript-node"])
        self.assertTrue(self.run_tailor("check")["in_sync"])

    def test_edited_unneeded_copy_needs_a_human_not_apply(self):
        self.write("requirements.txt", "torch\n")
        self.run_tailor("apply")
        (self.repo / ".claude/skills/stack-python-pytorch/SKILL.md").write_text("notes\n")
        self.write("requirements.txt", "numpy\n")
        out = self.run_tailor("check")                         # exit 0: nothing apply can fix
        self.assertEqual((out["modified"], out["unneeded"]), (["stack-python-pytorch"], []))
        self.assertIn("stack-python-pytorch", out["action"])
        self.run_tailor("apply")
        self.assertEqual(self.run_tailor("check")["modified"], ["stack-python-pytorch"])

    def test_edited_copy_missing_from_second_folder_is_not_drift(self):
        self.write("go.mod")
        self.run_tailor("apply")
        (self.repo / ".claude/skills/stack-go/SKILL.md").write_text("notes\n")
        shutil.rmtree(self.repo / ".agents/skills/stack-go")
        out = self.run_tailor("check")
        self.assertEqual((out["modified"], out["missing"]), (["stack-go"], []))

    def test_exclude_silences_a_name_and_foreign_skills_are_ignored(self):
        self.write("package.json", "{}")
        self.write(".factory-stacks.json", json.dumps({"version": 1, "exclude": ["stack-typescript-node"]}))
        self.write(".claude/skills/stack-typescript-node/SKILL.md", "our own version\n")
        self.write(".claude/skills/stack-mine/SKILL.md", "mine\n")
        out = self.run_tailor("check")
        self.assertEqual(out["action"], "none")
        self.run_tailor("apply")
        self.assertTrue((self.repo / ".claude/skills/stack-mine").is_dir())
        self.assertTrue((self.repo / ".claude/skills/stack-typescript-node").is_dir())

    def test_symlinked_copies_are_replaced_or_removed(self):
        self.write("go.mod")
        for d in (".claude/skills", ".agents/skills"):
            (self.repo / d).mkdir(parents=True)
            for s in ("stack-go", "stack-python"):
                (self.repo / d / s).symlink_to(self.factory / "skills" / s)
        out = self.run_tailor("apply")
        self.assertEqual((out["adopted"], out["removed"]), (["stack-go"], ["stack-python"]))
        go = self.repo / ".claude/skills/stack-go"
        self.assertTrue(go.is_dir() and not go.is_symlink())
        self.assertFalse(os.path.lexists(self.repo / ".claude/skills/stack-python"))
        self.assertTrue((self.factory / "skills/stack-python/SKILL.md").exists())
        self.assertTrue(self.run_tailor("check")["in_sync"])

    def test_malformed_manifest_is_a_usage_error(self):
        for bad in ({"tools": ["../x"]}, {"skills": {"stack-go": "x"}}, {"include": "stack-go"}, []):
            self.write(".factory-stacks.json", json.dumps(bad))
            res = subprocess.run([sys.executable, str(TAILOR), "check", "--project", str(self.repo)],
                                 capture_output=True, text=True, env=self.env, cwd=self.base)
            self.assertEqual(res.returncode, 2, (bad, res.stderr))
            self.assertNotIn("Traceback", res.stderr)

    def test_fixture_folders_are_not_markers(self):
        self.write("tests/fixtures/app/package.json", "{}")
        self.write("pkg/testdata/go.mod")
        self.assertEqual(self.skills(), {})

    def test_stale_copy_with_a_missing_folder_is_refreshed_everywhere(self):
        self.write("go.mod")
        self.run_tailor("apply", "--tools", "claude")
        (self.factory / "skills/stack-go/SKILL.md").write_text("new version\n")
        out = self.run_tailor("apply", "--tools", "claude,agents")
        self.assertEqual(out["updated"], ["stack-go"])
        for d in (".claude/skills", ".agents/skills"):
            self.assertEqual((self.repo / d / "stack-go/SKILL.md").read_text(), "new version\n")
        after = self.run_tailor("check")
        self.assertTrue(after["in_sync"])
        self.assertEqual(after["modified"], [])  # #24 TC13: refreshed copies are not reported as edited

    # #24 TC11
    def test_only_modified_copies_ask_the_user(self):
        self.write("go.mod")
        self.run_tailor("apply")
        (self.repo / ".claude/skills/stack-go/SKILL.md").write_text("edited here\n")
        out = self.run_tailor("check")
        self.assertEqual(out["modified"], ["stack-go"])
        self.assertTrue(out["action"].startswith("ask the user"), out["action"])

    def test_tracked_skill_removed_from_the_factory_is_pruned(self):
        self.write("go.mod")
        self.run_tailor("apply")
        shutil.rmtree(self.factory / "skills/stack-go")
        (self.repo / "go.mod").unlink()
        self.assertEqual(self.run_tailor("check", code=1)["unneeded"], ["stack-go"])
        self.assertEqual(self.run_tailor("apply")["removed"], ["stack-go"])
        self.assertFalse((self.repo / ".claude/skills/stack-go").exists())

    def test_differing_copy_action_says_it_may_be_an_older_version(self):
        self.write("go.mod")
        self.write(".claude/skills/stack-go/SKILL.md", "from an older factory\n")
        self.assertIn("older factory version", self.run_tailor("check")["action"])


def text(rel):
    return (ROOT / rel).read_text()


class SkillTextTest(unittest.TestCase):
    """The rule "re-check the tailoring after a stack change" is stated where agents act (#22)."""

    # TC21
    def test_bootstrap_and_new_project_run_apply(self):
        boot = text("skills/factory-bootstrap/SKILL.md")
        self.assertIn("python3 scripts/stack_tailor.py apply", boot)
        self.assertIn(".factory-stacks.json", boot)
        self.assertIn("../factory-bootstrap/scripts/stack_tailor.py apply", text("skills/factory-new-project/SKILL.md"))

    # #24 TC11
    def test_workflow_explains_modified_copies(self):
        step0 = text("skills/factory-workflow/SKILL.md").split("## Step 0")[1].split("\n## ")[0]
        self.assertIn("older factory version", step0)
        self.assertIn("delete the copy", step0)
        self.assertNotIn("`exclude` the skill", step0)

    # TC22
    def test_workflow_checks_at_task_start_and_self_verify(self):
        wf = text("skills/factory-workflow/SKILL.md")
        step0 = wf.split("## Step 0")[1].split("\n## ")[0]
        self.assertIn("../factory-bootstrap/scripts/stack_tailor.py check", step0)
        row = next(l for l in wf.splitlines() if l.startswith("| 8 | Self-verify"))
        self.assertIn("stack_tailor.py check", row)
        self.assertIn("status.md", step0)

    # TC23
    def test_agents_templates_tell_agents_to_recheck_after_stack_change(self):
        for rel in ("skills/factory-bootstrap/templates/AGENTS.md", "skills/factory-new-project/templates/common/AGENTS.md"):
            body = text(rel)
            self.assertIn("factory-bootstrap/scripts/stack_tailor.py check", body, rel)
            self.assertIn("stack change", body.lower(), rel)

    # TC24
    def test_change_making_skills_have_recheck_rule_and_meta_adds_marker(self):
        for skill in ("build-implement-tdd", "ops-dependency-upgrade", "define-architecture-design"):
            self.assertIn("../factory-bootstrap/scripts/stack_tailor.py check", text(f"skills/{skill}/SKILL.md"), skill)
        meta = text("skills/meta-stack-skill/SKILL.md")
        self.assertIn("references/stack-markers.json", meta)
        self.assertIn("stack_tailor.py apply", meta)
        self.assertNotIn("install.sh --global      # links any new skills", meta)


if __name__ == "__main__":
    unittest.main()
