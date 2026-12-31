"""stack_coverage.py: coverage report, aliases, factory-root resolution, install pointer."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "skills/meta-stack-skill/scripts/stack_coverage.py"


def fake_factory(base: Path, skills=("stack-python",), packs=("python",)) -> Path:
    f = base / "factory"
    for s in skills:
        (f / "skills" / s).mkdir(parents=True)
        (f / "skills" / s / "SKILL.md").write_text(f"---\nname: {s}\n---\n")
    for p in packs:
        (f / "skills/factory-new-project/templates/stacks" / p).mkdir(parents=True)
    (f / "scripts").mkdir(parents=True, exist_ok=True)
    (f / "scripts/validate.py").write_text("")
    return f


class CoverageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.home = self.base / "home"
        self.home.mkdir()
        self.env = {k: v for k, v in os.environ.items() if k != "SOFTWARE_FACTORY_ROOT"}
        self.env["HOME"] = str(self.home)

    def tearDown(self):
        self.tmp.cleanup()

    def run_cov(self, *args, env=None, script=SCRIPT):
        # The script also searches the cwd's parents for installs; run from the temp dir so a
        # checkout under the real home does not find the developer's own skills.
        res = subprocess.run([sys.executable, str(script), *args], capture_output=True, text=True,
                             env=dict(self.env, **(env or {})), cwd=self.base)
        self.assertEqual(res.returncode, 0, res.stderr)
        return json.loads(res.stdout)

    # TC8 (real repo)
    def test_coverage_complete_for_python(self):
        out = self.run_cov("--stack", "python", env={"SOFTWARE_FACTORY_ROOT": str(ROOT)})
        self.assertTrue(out["language_skill"]["exists"])
        self.assertTrue(out["scaffold_pack"]["exists"])
        self.assertEqual(out["missing"], [])
        # HOME is an empty temp dir here, so the skill exists but is not installed
        self.assertEqual(out["reinstall_needed"], ["stack-python"])
        self.assertIn("stack_tailor.py apply", out["action"])
        (self.home / ".claude/skills/stack-python").mkdir(parents=True)
        (self.home / ".claude/skills/stack-python/SKILL.md").write_text("---\nname: stack-python\n---\n")
        out = self.run_cov("--stack", "python", env={"SOFTWARE_FACTORY_ROOT": str(ROOT)})
        self.assertEqual(out["action"], "none")

    # TC9
    def test_coverage_reports_missing_framework_skill(self):
        f = fake_factory(self.base)
        out = self.run_cov("--stack", "python", "--framework", "FastAPI", env={"SOFTWARE_FACTORY_ROOT": str(f)})
        self.assertEqual(out["framework_skill"]["name"], "stack-python-fastapi")
        self.assertFalse(out["framework_skill"]["exists"])
        self.assertEqual(out["missing"], ["stack-python-fastapi"])
        self.assertIn("meta-stack-skill", out["action"])

    # TC10
    def test_coverage_unknown_language_missing_everything(self):
        f = fake_factory(self.base)
        out = self.run_cov("--stack", "elixir", "--framework", "phoenix", env={"SOFTWARE_FACTORY_ROOT": str(f)})
        self.assertEqual(out["missing"], ["stack-elixir", "stack-elixir-phoenix", "scaffold pack: elixir"])

    # TC11
    def test_aliases_normalize(self):
        f = fake_factory(self.base)
        cases = {"ts": "typescript-node", "Node.js": "typescript-node", "golang": "go", "C#": "dotnet",
                 "kotlin": "java-kotlin", "py": "python", ".NET": "dotnet"}
        for raw, want in cases.items():
            out = self.run_cov("--stack", raw, env={"SOFTWARE_FACTORY_ROOT": str(f)})
            self.assertEqual(out["stack"], want, raw)
        out = self.run_cov("--stack", "python", "--framework", "Next.js", env={"SOFTWARE_FACTORY_ROOT": str(f)})
        self.assertEqual(out["framework"], "nextjs")

    # TC21 (PR #7 review, Major)
    def test_project_level_install_counts_as_installed(self):
        project = self.base / "proj"
        (project / ".claude/skills/stack-python").mkdir(parents=True)
        (project / ".claude/skills/stack-python/SKILL.md").write_text("---\nname: stack-python\n---\n")
        (project / "src").mkdir()
        res = subprocess.run([sys.executable, str(SCRIPT), "--stack", "python"], capture_output=True, text=True,
                             cwd=project / "src", env=dict(self.env, SOFTWARE_FACTORY_ROOT=str(ROOT)))
        out = json.loads(res.stdout)
        self.assertTrue(out["language_skill"]["installed"])
        self.assertEqual(Path(out["language_skill"]["installed_at"][0]).resolve(),
                         (project / ".claude/skills/stack-python").resolve())
        self.assertEqual(out["reinstall_needed"], [])
        self.assertEqual(out["action"], "none")

    # TC22 (PR #7 review, Minor)
    def test_framework_slug_is_a_valid_skill_name(self):
        f = fake_factory(self.base)
        out = self.run_cov("--stack", "python", "--framework", "F#", env={"SOFTWARE_FACTORY_ROOT": str(f)})
        self.assertRegex(out["framework_skill"]["name"], r"^[a-z0-9]+(-[a-z0-9]+)*$")
        out = self.run_cov("--stack", "C#", env={"SOFTWARE_FACTORY_ROOT": str(f)})
        self.assertEqual(out["stack"], "dotnet")

    # TC12
    def test_root_from_env_wins(self):
        env_root = fake_factory(self.base / "a")
        ptr_root = fake_factory(self.base / "b")
        (self.home / ".software-factory").mkdir()
        (self.home / ".software-factory/factory-root").write_text(str(ptr_root) + "\n")
        out = self.run_cov("--stack", "python", env={"SOFTWARE_FACTORY_ROOT": str(env_root)})
        self.assertEqual((Path(out["factory_root"]), out["root_source"]), (env_root.resolve(), "env"))

    # TC13
    def test_root_from_pointer_file(self):
        ptr_root = fake_factory(self.base / "b")
        (self.home / ".software-factory").mkdir()
        (self.home / ".software-factory/factory-root").write_text(str(ptr_root) + "\n")
        out = self.run_cov("--stack", "python")
        self.assertEqual((Path(out["factory_root"]), out["root_source"]), (ptr_root.resolve(), "pointer"))

    # TC14
    def test_root_from_script_realpath_through_symlink(self):
        f = fake_factory(self.base, skills=())
        dest = f / "skills/meta-stack-skill/scripts"
        dest.mkdir(parents=True)
        shutil.copy(SCRIPT, dest / "stack_coverage.py")
        link_dir = self.home / ".claude/skills"
        link_dir.mkdir(parents=True)
        (link_dir / "meta-stack-skill").symlink_to(f / "skills/meta-stack-skill")
        out = self.run_cov("--stack", "python", script=link_dir / "meta-stack-skill/scripts/stack_coverage.py")
        self.assertEqual((Path(out["factory_root"]), out["root_source"]), (f.resolve(), "script"))
        self.assertFalse(out["language_skill"]["exists"])

    # TC15
    def test_install_writes_and_uninstall_removes_pointer(self):
        env = dict(self.env)
        res = subprocess.run(["bash", str(ROOT / "scripts/install.sh"), "--global", "--tools", "claude"],
                             capture_output=True, text=True, env=env)
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
        pointer = self.home / ".software-factory/factory-root"
        common = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--path-format=absolute", "--git-common-dir"],
                                capture_output=True, text=True).stdout.strip()
        main_checkout = Path(common).parent if common else ROOT      # a linked worktree points at the main clone
        self.assertEqual(Path(pointer.read_text().strip()).resolve(), main_checkout.resolve())
        out = self.run_cov("--stack", "python")
        self.assertEqual(out["root_source"], "pointer")
        # #22: a global install leaves stack skills out; they are tailored into each repo
        self.assertFalse(out["language_skill"]["installed"])
        self.assertIn("stack_tailor.py apply", out["action"])
        res = subprocess.run(["bash", str(ROOT / "scripts/uninstall.sh"), "--global"],
                             capture_output=True, text=True, env=env)
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
        self.assertFalse(pointer.exists())

    # TC19 (#22)
    def test_coverage_counts_project_copies_and_advises_apply(self):
        out = self.run_cov("--stack", "go", env={"SOFTWARE_FACTORY_ROOT": str(ROOT)})
        self.assertEqual(out["reinstall_needed"], ["stack-go"])
        self.assertIn(str(ROOT / "skills/factory-bootstrap/scripts/stack_tailor.py") + " apply", out["action"])
        self.assertNotIn("install.sh", out["action"])
        keys = set(out)
        copy = self.base / ".claude/skills/stack-go"          # a tailored copy in the project (the cwd)
        copy.mkdir(parents=True)
        (copy / "SKILL.md").write_text("---\nname: stack-go\n---\n")
        out = self.run_cov("--stack", "go", env={"SOFTWARE_FACTORY_ROOT": str(ROOT)})
        self.assertEqual([Path(p).resolve() for p in out["language_skill"]["installed_at"]], [copy.resolve()])
        self.assertEqual((out["action"], set(out)), ("none", keys))


if __name__ == "__main__":
    unittest.main()
