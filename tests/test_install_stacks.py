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


if __name__ == "__main__":
    unittest.main()
