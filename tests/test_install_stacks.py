"""install.sh and stack tailoring (issue #22): global installs skip stack skills, projects are tailored."""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STACKS = sorted(d.name for d in (ROOT / "skills").iterdir() if d.name.startswith("stack-"))


class InstallStacksTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name).resolve()
        self.home = self.base / "home"
        self.home.mkdir()
        self.env = {k: v for k, v in os.environ.items() if k != "SOFTWARE_FACTORY_ROOT"}
        self.env["HOME"] = str(self.home)

    def tearDown(self):
        self.tmp.cleanup()

    def sh(self, script, *args):
        res = subprocess.run(["bash", str(ROOT / "scripts" / script), *args], capture_output=True, text=True,
                             env=self.env, cwd=self.base)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        return res.stdout

    def linked(self, where):
        d = self.home / where
        return sorted(p.name for p in d.iterdir() if p.name.startswith("stack-")) if d.is_dir() else []

    # TC16
    def test_global_install_links_no_stack_skills_unless_with_stacks(self):
        self.sh("install.sh", "--global", "--tools", "claude,codex")
        self.assertEqual(self.linked(".claude/skills"), [])
        self.assertEqual(self.linked(".agents/skills"), [])
        self.assertTrue((self.home / ".claude/skills/factory-bootstrap").is_symlink())
        self.sh("install.sh", "--global", "--tools", "claude", "--with-stacks")
        self.assertEqual(self.linked(".claude/skills"), STACKS)

    # TC17
    def test_global_reinstall_prunes_recorded_stack_links_only(self):
        self.sh("install.sh", "--global", "--tools", "claude", "--with-stacks")   # an install from before #22
        mine = self.home / ".claude/skills/stack-mine"
        mine.mkdir()
        (mine / "SKILL.md").write_text("mine\n")
        out = self.sh("install.sh", "--global", "--tools", "claude")
        self.assertEqual(self.linked(".claude/skills"), ["stack-mine"])
        for s in STACKS:
            self.assertIn(f"pruned {self.home}/.claude/skills/{s}", out)
        manifest = (self.home / ".software-factory/manifest-global.txt").read_text()
        self.assertNotIn("/stack-", manifest)
        self.assertIn("factory-bootstrap", manifest)
        self.assertTrue((self.home / ".claude/skills/factory-workflow").is_symlink())

    # TC18
    def test_project_install_tailors_and_uninstall_removes_it(self):
        repo = self.base / "repo"
        repo.mkdir()
        (repo / "pyproject.toml").write_text('[project]\ndependencies = ["torch>=2"]\n')
        out = self.sh("install.sh", "--project", str(repo), "--tools", "claude")
        self.assertIn("tailored", out)
        skills = sorted(p.name for p in (repo / ".claude/skills").iterdir() if p.name.startswith("stack-"))
        self.assertEqual(skills, ["stack-python", "stack-python-pytorch"])
        tailoring = json.loads((repo / ".factory-stacks.json").read_text())
        self.assertEqual(tailoring["tools"], ["claude"])
        self.sh("uninstall.sh", "--project", str(repo))
        self.assertFalse((repo / ".claude").exists())
        self.assertFalse((repo / ".factory-stacks.json").exists())
        self.assertTrue((repo / "pyproject.toml").exists())

    def test_project_uninstall_keeps_files_tailoring_did_not_create(self):
        repo = self.base / "repo"
        (repo / ".claude/skills/stack-mine").mkdir(parents=True)
        (repo / ".claude/skills/stack-mine/SKILL.md").write_text("mine\n")
        (repo / "go.mod").write_text("module x\n")
        (repo / ".factory-stacks.json").write_text(json.dumps({"version": 1, "exclude": ["stack-rust"]}))
        self.sh("install.sh", "--project", str(repo), "--tools", "claude")
        self.assertTrue((repo / ".claude/skills/stack-go").is_dir())
        self.sh("uninstall.sh", "--project", str(repo), "--force")
        self.assertFalse((repo / ".claude/skills/stack-go").exists())
        self.assertEqual((repo / ".claude/skills/stack-mine/SKILL.md").read_text(), "mine\n")
        self.assertIn("stack-rust", (repo / ".factory-stacks.json").read_text())

    def test_uninstall_keeps_a_tailoring_file_the_user_customised(self):
        repo = self.base / "repo"
        repo.mkdir()
        (repo / "go.mod").write_text("module x\n")
        self.sh("install.sh", "--project", str(repo), "--tools", "claude")
        cfg = json.loads((repo / ".factory-stacks.json").read_text())
        cfg["exclude"] = ["stack-rust"]
        (repo / ".factory-stacks.json").write_text(json.dumps(cfg))
        out = self.sh("uninstall.sh", "--project", str(repo))
        self.assertIn("stack-rust", (repo / ".factory-stacks.json").read_text())
        self.assertIn("keep", out)

    def test_project_install_fails_when_tailoring_fails(self):
        repo = self.base / "repo"
        repo.mkdir()
        (repo / ".factory-stacks.json").write_text("{not json")
        res = subprocess.run(["bash", str(ROOT / "scripts/install.sh"), "--project", str(repo), "--tools", "claude"],
                             capture_output=True, text=True, env=self.env, cwd=self.base)
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("stack tailoring failed", res.stdout + res.stderr)

    def test_global_prune_reports_a_differing_copy_it_keeps(self):
        self.sh("install.sh", "--global", "--tools", "claude", "--with-stacks", "--copy")
        (self.home / ".claude/skills/stack-go/SKILL.md").write_text("edited\n")
        out = self.sh("install.sh", "--global", "--tools", "claude", "--copy")
        self.assertIn(f"kept   {self.home}/.claude/skills/stack-go", out)
        self.assertTrue((self.home / ".claude/skills/stack-go").is_dir())
        self.assertFalse((self.home / ".claude/skills/stack-rust").exists())

    def test_global_prune_dry_run_writes_nothing(self):
        self.sh("install.sh", "--global", "--tools", "claude", "--with-stacks")
        before = sorted(p.name for p in (self.home / ".software-factory").iterdir())
        self.sh("install.sh", "--global", "--tools", "claude", "--dry-run")
        self.assertEqual(sorted(p.name for p in (self.home / ".software-factory").iterdir()), before)
        self.assertEqual(self.linked(".claude/skills"), STACKS)

    # #24 TC12
    def test_uninstall_keep_messages(self):
        repo = self.base / "repo"
        repo.mkdir()
        (repo / "go.mod").write_text("module x\n")
        self.sh("install.sh", "--project", str(repo), "--tools", "claude")
        cfg = json.loads((repo / ".factory-stacks.json").read_text())
        (repo / ".factory-stacks.json").write_text(json.dumps(dict(cfg, exclude=["stack-rust"])))
        out = self.sh("uninstall.sh", "--project", str(repo), "--force")
        self.assertIn("has include/exclude settings", out)
        self.assertIn("--force does not remove it", out)
        self.assertIn("run uninstall again", out)
        (repo / ".factory-stacks.json").write_text("{broken")
        out = self.sh("uninstall.sh", "--project", str(repo))
        self.assertIn("cannot be read", out)
        self.assertNotIn("include/exclude", out)

    # #24 TC13
    def test_install_fails_when_manifest_read_fails(self):
        repo = self.base / "repo"
        repo.mkdir()
        (repo / "go.mod").write_text("module x\n")
        real = subprocess.run(["bash", "-c", "command -v python3"], capture_output=True, text=True).stdout.strip()
        # The fake python3 fails only the manifest read in install.sh's project block
        # (the `-c '... .get("skills", {}) ...'` line); keep the two in step.
        fake = self.base / "bin"
        fake.mkdir()
        (fake / "python3").write_text(
            "#!/bin/bash\n"
            'if [[ "$1" == -c && "$2" == *\'get("skills"\'* ]]; then exit 1; fi\n'
            f'exec "{real}" "$@"\n')
        (fake / "python3").chmod(0o755)
        env = dict(self.env, PATH=f"{fake}:{self.env['PATH']}")
        res = subprocess.run(["bash", str(ROOT / "scripts/install.sh"), "--project", str(repo), "--tools", "claude"],
                             capture_output=True, text=True, env=env, cwd=self.base)
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("cannot read", res.stderr)

    # #24 TC9
    def test_install_prints_combined_listing_and_warns_over_budget(self):
        other = self.home / ".claude/skills/other-pack-skill"
        other.mkdir(parents=True)
        (other / "SKILL.md").write_text("---\nname: other-pack-skill\ndescription: Other pack. Use for x.\n---\nbody\n")
        out = self.sh("install.sh", "--global", "--tools", "claude")
        line = next(l for l in out.splitlines() if l.startswith("listing:"))
        total = int(line.split()[1])
        self.assertIn("all packs", line)
        self.assertGreater(total, len("other-pack-skill") + len("Other pack. Use for x."))
        self.assertNotIn("warning: the skill listing", out)
        (other / "SKILL.md").write_text("---\nname: other-pack-skill\ndescription: " + "y" * 9000 + "\n---\n")
        out = self.sh("install.sh", "--global", "--tools", "claude")
        self.assertIn("warning: the skill listing", out)
        self.assertIn("--project", out)
        self.assertIn("skillListingBudgetFraction", out)
        repo = self.base / "repo"
        repo.mkdir()
        out = self.sh("install.sh", "--project", str(repo), "--tools", "claude")
        self.assertIn("warning: the skill listing", out)
        self.assertIn("Move a pack out of ~/.claude", out)
        self.assertNotIn("install.sh --project <repo>", out)


if __name__ == "__main__":
    unittest.main()
