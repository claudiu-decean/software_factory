"""Worktree support in gh_flow.py: real git repos in temp dirs plus the fake gh CLI."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "skills/factory-github-flow/scripts/gh_flow.py"
FAKE = Path(__file__).resolve().parent / "fake_gh.py"
BRANCH = "feat/4-worktrees"


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


class WorktreeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        origin = base / "origin.git"
        git(base, "init", "-q", "--bare", "-b", "main", str(origin))
        self.repo = base / "proj"
        git(base, "clone", "-q", str(origin), str(self.repo))
        for k, v in (("user.email", "t@example.com"), ("user.name", "t"), ("commit.gpgsign", "false")):
            git(self.repo, "config", k, v)
        (self.repo / "README.md").write_text("hi\n")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-q", "-m", "init")
        git(self.repo, "push", "-q", "origin", "main")
        # untracked spec folder with an issue already recorded (as after `gh_flow.py issue`)
        self.spec = self.repo / "docs/specs/4-worktrees"
        self.spec.mkdir(parents=True)
        (self.spec / "spec.md").write_text("# Spec 4: Worktrees\n\n- AC1.1: Given x, when y, then z.\n")
        (self.spec / "status.md").write_text("# Status: 4\n\n- **Track:** Full\n")
        (self.spec / ".github-flow.json").write_text(json.dumps({"issue": 4, "type": "feat", "complete": True}))
        bindir = base / "bin"
        bindir.mkdir()
        (bindir / "gh").write_text(f'#!/bin/sh\nexec "{sys.executable}" "{FAKE}" "$@"\n')
        (bindir / "gh").chmod(0o755)
        self.log = base / "gh.log"
        self.env = dict(os.environ, PATH=f"{bindir}{os.pathsep}{os.environ['PATH']}", FAKE_GH_LOG=str(self.log),
                        FAKE_GH_GIT="1", FAKE_GH_HEAD=BRANCH,
                        GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com",
                        GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com")
        self.default_wt = base / "proj.worktrees" / "4-worktrees"

    def tearDown(self):
        self.tmp.cleanup()

    def run_flow(self, *args, env=None, ok=True, cwd=None):
        res = subprocess.run([sys.executable, str(SCRIPT), *args], cwd=cwd or self.repo, capture_output=True,
                             text=True, env=dict(self.env, **(env or {})))
        if ok:
            self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
        return res

    def make_worktree(self, *extra):
        return json.loads(self.run_flow("branch", "docs/specs/4-worktrees", "--worktree", *extra).stdout)

    # TC1 + TC4
    def test_branch_worktree_default_path(self):
        out = self.make_worktree()
        wt = Path(out["worktree"])
        self.assertEqual(wt.resolve(), self.default_wt.resolve())
        self.assertEqual(git(wt, "branch", "--show-current"), BRANCH)
        self.assertIn(BRANCH, git(self.repo, "ls-remote", "--heads", "origin"))
        moved = wt / "docs/specs/4-worktrees"                     # untracked spec moved with the work
        self.assertTrue((moved / "spec.md").exists())
        self.assertFalse(self.spec.exists())
        state = json.loads((moved / ".github-flow.json").read_text())
        self.assertEqual(Path(state["worktree"]).resolve(), wt.resolve())
        self.assertEqual(state["branch"], BRANCH)
        self.assertIn("Worktree", (moved / "status.md").read_text())

    # TC2
    def test_branch_worktree_does_not_switch_current_checkout(self):
        self.make_worktree()
        self.assertEqual(git(self.repo, "branch", "--show-current"), "main")
        develop = [json.loads(l)["argv"] for l in self.log.read_text().splitlines()
                   if json.loads(l)["argv"][:2] == ["issue", "develop"]][0]
        self.assertNotIn("--checkout", develop)

    # TC3
    def test_branch_worktree_custom_path(self):
        custom = Path(self.tmp.name) / "elsewhere"
        out = self.make_worktree("--path", str(custom))
        self.assertEqual(Path(out["worktree"]).resolve(), custom.resolve())
        self.assertEqual(git(custom, "branch", "--show-current"), BRANCH)

    # TC5
    def test_branch_worktree_refuses_existing_path(self):
        self.default_wt.mkdir(parents=True)
        res = self.run_flow("branch", "docs/specs/4-worktrees", "--worktree", ok=False)
        self.assertEqual(res.returncode, 2)
        self.assertIn("already exists", res.stderr)
        self.assertFalse(self.log.exists())                       # gh never called
        self.assertTrue(self.spec.exists())

    # TC6
    def test_cleanup_refuses_unmerged_pr(self):
        self.make_worktree()
        res = self.run_flow("cleanup", "7", ok=False)
        self.assertEqual(res.returncode, 2)
        self.assertIn("not merged", res.stderr)
        self.assertTrue(self.default_wt.exists())

    # TC7
    def test_cleanup_after_merge_removes_worktree_and_branch(self):
        self.make_worktree()
        # simulate GitHub: squash-merge to main, delete the remote branch
        (self.default_wt / "feature.txt").write_text("done\n")
        git(self.default_wt, "add", ".")
        git(self.default_wt, "commit", "-q", "-m", "feat: worktrees")
        git(self.default_wt, "push", "-q", "origin", f"HEAD:refs/heads/{BRANCH}")
        git(self.default_wt, "push", "-q", "origin", "HEAD:main")
        git(self.repo, "push", "-q", "origin", f":refs/heads/{BRANCH}")
        out = json.loads(self.run_flow("cleanup", "7", env={"FAKE_GH_PR_STATE": "MERGED"}).stdout)
        self.assertTrue(out["worktree_removed"])
        self.assertFalse(self.default_wt.exists())
        self.assertNotIn(BRANCH, git(self.repo, "branch", "--list"))
        self.assertNotIn(BRANCH, git(self.repo, "branch", "-r"))  # pruned
        self.assertTrue((self.repo / "feature.txt").exists())     # main fast-forwarded
        self.assertFalse(self.default_wt.parent.exists())          # empty worktrees parent removed

    # TC11 (PR #6 review, Major)
    def test_cleanup_from_inside_the_worktree(self):
        self.make_worktree()
        git(self.default_wt, "add", ".")                     # the moved spec is committed with the work
        git(self.default_wt, "commit", "-q", "-m", "feat: worktrees")
        git(self.default_wt, "push", "-q", "origin", "HEAD:main")
        git(self.repo, "push", "-q", "origin", f":refs/heads/{BRANCH}")
        res = self.run_flow("cleanup", "7", env={"FAKE_GH_PR_STATE": "MERGED"}, cwd=self.default_wt)
        out = json.loads(res.stdout)
        self.assertIn("cd ", res.stderr)                     # told the shell's cwd is gone
        self.assertTrue(out["worktree_removed"])
        self.assertFalse(self.default_wt.exists())
        self.assertNotIn(BRANCH, git(self.repo, "branch", "--list"))
        self.assertEqual(git(self.repo, "branch", "--show-current"), "main")

    # TC12 (PR #6 review, Minor)
    def test_branch_worktree_reuses_existing_local_branch(self):
        git(self.repo, "branch", BRANCH)                    # e.g. left from an earlier plain `branch`
        out = self.make_worktree()
        self.assertEqual(git(Path(out["worktree"]), "branch", "--show-current"), BRANCH)

    # TC13 (#9 AC1.1, AC1.2)
    def test_cleanup_reports_worktree_already_removed(self):
        self.make_worktree()
        git(self.repo, "worktree", "remove", "--force", str(self.default_wt))   # what gh did on an instant merge
        git(self.repo, "branch", "-D", BRANCH)
        out = json.loads(self.run_flow("cleanup", "7", env={"FAKE_GH_PR_STATE": "MERGED"}).stdout)
        self.assertEqual(out["worktree"], "already removed")
        self.assertFalse(out["worktree_removed"])
        self.assertFalse(self.default_wt.parent.exists())          # empty proj.worktrees/ removed

    # TC15 (#9 AC1.1: a plain checkout is not reported as removed)
    def test_cleanup_plain_branch_reports_no_worktree(self):
        git(self.repo, "switch", "-q", "-c", BRANCH)
        git(self.repo, "switch", "-q", "main")
        out = json.loads(self.run_flow("cleanup", "7", env={"FAKE_GH_PR_STATE": "MERGED"}).stdout)
        self.assertEqual(out["worktree"], "none")
        self.assertTrue(out["branch_deleted"])

    # TC14 (#9 AC1.2)
    def test_cleanup_keeps_non_empty_worktrees_parent(self):
        self.make_worktree()
        other = self.default_wt.parent / "99-other"
        other.mkdir()
        (other / "keep.txt").write_text("x")
        git(self.default_wt, "add", ".")
        git(self.default_wt, "commit", "-q", "-m", "wip")
        out = json.loads(self.run_flow("cleanup", "7", env={"FAKE_GH_PR_STATE": "MERGED"}).stdout)
        self.assertTrue(out["worktree_removed"])
        self.assertTrue((other / "keep.txt").exists())

    # TC8
    def test_cleanup_refuses_dirty_worktree_without_force(self):
        self.make_worktree()
        (self.default_wt / "wip.txt").write_text("uncommitted\n")
        res = self.run_flow("cleanup", "7", env={"FAKE_GH_PR_STATE": "MERGED"}, ok=False)
        self.assertEqual(res.returncode, 2)
        self.assertIn("uncommitted", res.stderr)
        self.assertTrue(self.default_wt.exists())
        out = json.loads(self.run_flow("cleanup", "7", "--force", env={"FAKE_GH_PR_STATE": "MERGED"}).stdout)
        self.assertTrue(out["worktree_removed"])
        self.assertFalse(self.default_wt.exists())


if __name__ == "__main__":
    unittest.main()
