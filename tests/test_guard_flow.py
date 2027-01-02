"""Tests for 4-ring mandatory flow enforcement: factory-flow.yml, doctor, pre-commit, guard_flow, install_hooks."""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills/factory-github-flow/scripts"))
sys.path.insert(0, str(ROOT / "scripts"))
import gh_flow  # noqa: E402
import guard_flow  # noqa: E402
import install_hooks  # noqa: E402


def _init_repo(path: Path, *, branch: str = "main", factory: bool = True) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-b", branch], cwd=path, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "t@example.com"], cwd=path, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=path, check=True)
    if factory:
        (path / "AGENTS.md").write_text(
            "## Software factory\nUse `factory-github-flow`. A separate agent reviews every PR.\n",
            encoding="utf-8",
        )
    else:
        (path / "README.md").write_text("plain repo\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=path, check=True)
    subprocess.run(["git", "commit", "-m", "chore: init"], cwd=path, check=True, capture_output=True)
    return path


class WorkflowAndPreCommitTest(unittest.TestCase):
    # TC1
    def test_factory_flow_workflow_template(self):
        wf = ROOT / "skills/factory-new-project/templates/common/.github/workflows/factory-flow.yml"
        self.assertTrue(wf.is_file())
        text = wf.read_text(encoding="utf-8")
        self.assertIn("pull_request:", text)
        self.assertIn("pull_request_review:", text)
        self.assertNotIn("uses:", text)
        self.assertIn("factory-agent-review verdict=", text)

    # TC3
    def test_pre_commit_template_has_branch_and_pre_push_guards(self):
        pc = ROOT / "skills/factory-new-project/templates/common/.pre-commit-config.yaml"
        text = pc.read_text(encoding="utf-8")
        self.assertIn("no-commit-to-branch", text)
        self.assertIn("factory-pre-push-guard", text)
        self.assertIn("pre-push", text)


class GuardFlowTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.repo_main = _init_repo(self.base / "repo_main", branch="main", factory=True)
        self.repo_feat = _init_repo(self.base / "repo_feat", branch="feat/12-demo", factory=True)
        self.repo_plain = _init_repo(self.base / "repo_plain", branch="main", factory=False)

    def tearDown(self):
        self.tmp.cleanup()

    # TC4
    def test_blocks_protected_pushes_merges_approves_and_unlinked_branches(self):
        blocked = [
            (self.repo_main, "git push origin main"),
            (self.repo_feat, "git push origin HEAD:main"),
            (self.repo_feat, "git push origin HEAD:refs/heads/master"),
            (self.repo_main, "git push"),
            (self.repo_main, "git merge feat/12-demo"),
            (self.repo_feat, "gh pr merge 97 --squash"),
            (self.repo_feat, "gh pr review 97 --approve"),
            (self.repo_feat, "gh pr review 97 -a"),
            (self.repo_main, "git checkout -b perf/no-issue"),
            (self.repo_main, "git switch -c feat/no-issue"),
            (self.repo_main, "git status && git push origin main"),
        ]
        for cwd, cmd in blocked:
            reason = guard_flow.check_command(cmd, cwd)
            self.assertIsNotNone(reason, f"expected block for {cmd!r} in {cwd.name}")

    def test_allows_valid_flow_commands_and_plain_repos(self):
        allowed = [
            (self.repo_feat, "git push -u origin feat/12-demo"),
            (self.repo_feat, "python3 skills/factory-github-flow/scripts/gh_flow.py automerge 97"),
            (self.repo_feat, "gh pr merge 97 --disable-auto"),
            (self.repo_main, "git merge --ff-only origin/main"),
            (self.repo_feat, "git merge origin/main"),
            (self.repo_main, "git checkout -b chore/cleanup"),
            (self.repo_main, "git checkout -b docs/update-readme"),
            (self.repo_main, "git switch -c fix/42-bug"),
            (self.repo_plain, "git push origin main"),
            (self.repo_plain, "gh pr merge 1 --squash"),
        ]
        for cwd, cmd in allowed:
            reason = guard_flow.check_command(cmd, cwd)
            self.assertIsNone(reason, f"unexpected block for {cmd!r} in {cwd.name}: {reason}")

    def test_bypass_env_and_file_edits(self):
        target_main = str(self.repo_main / "src.py")
        target_feat = str(self.repo_feat / "src.py")
        self.assertIsNotNone(guard_flow.check_file_edit(target_main, self.repo_main))
        self.assertIsNone(guard_flow.check_file_edit(target_feat, self.repo_feat))
        self.assertIsNone(guard_flow.check_file_edit(str(self.repo_plain / "src.py"), self.repo_plain))
        with mock.patch.dict(os.environ, {"FACTORY_BYPASS_GUARD": "1"}):
            self.assertIsNone(guard_flow.check_command("git push origin main", self.repo_main))
            self.assertIsNone(guard_flow.check_file_edit(target_main, self.repo_main))

    def test_git_pre_push_mode(self):
        bad = ["refs/heads/main aaa refs/heads/main bbb"]
        self.assertIsNotNone(guard_flow.check_git_pre_push(bad))
        unlinked = ["refs/heads/perf/foo aaa refs/heads/perf/foo 000"]
        self.assertIsNotNone(guard_flow.check_git_pre_push(unlinked))
        good = [
            "refs/heads/feat/33-flow aaa refs/heads/feat/33-flow 000",
            "refs/heads/chore/tidy aaa refs/heads/chore/tidy 000",
        ]
        self.assertIsNone(guard_flow.check_git_pre_push(good))

    # TC5
    def test_antigravity_and_claude_hook_json_schemas(self):
        agy_deny = json.dumps({
            "cwd": str(self.repo_main),
            "toolCall": {"name": "run_command", "args": {"CommandLine": "gh pr merge 5 --squash"}},
        })
        code, out, err = guard_flow._handle_hook_json(agy_deny)
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertEqual(json.loads(out)["decision"], "deny")

        agy_ok = json.dumps({
            "cwd": str(self.repo_feat),
            "toolCall": {"name": "write_file", "args": {"Path": str(self.repo_feat / "a.py")}},
        })
        code, out, _ = guard_flow._handle_hook_json(agy_ok)
        self.assertEqual((code, json.loads(out)), (0, {}))

        claude_deny = json.dumps({
            "cwd": str(self.repo_main),
            "tool_name": "Bash",
            "tool_input": {"command": "git push origin main"},
        })
        code, out, err = guard_flow._handle_hook_json(claude_deny)
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("Blocked by factory-flow guard", err)

        claude_ok = json.dumps({
            "cwd": str(self.repo_feat),
            "tool_name": "Edit",
            "tool_input": {"file_path": str(self.repo_feat / "a.py")},
        })
        code, out, err = guard_flow._handle_hook_json(claude_ok)
        self.assertEqual((code, out, err), (0, "", ""))


class InstallHooksTest(unittest.TestCase):
    # TC6
    def test_install_idempotent_preserves_existing_and_uninstalls_cleanly(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            claude_cfg = base / ".claude/settings.json"
            claude_cfg.parent.mkdir(parents=True)
            claude_cfg.write_text(json.dumps({"permissions": {"allow": ["Read"]}}), encoding="utf-8")

            agy_cfg = base / ".agents/hooks.json"
            agy_cfg.parent.mkdir(parents=True)
            agy_cfg.write_text(json.dumps({"user-hook": {"Stop": []}}), encoding="utf-8")

            guard = str(base / "guard_flow.py")
            with redirect_stdout(io.StringIO()):
                install_hooks.main(["install", "--mode", "project", "--base", str(base),
                                    "--guard", guard, "--tools", "claude,gemini"])
                install_hooks.main(["install", "--mode", "project", "--base", str(base),
                                    "--guard", guard, "--tools", "claude,gemini"])

            cd = json.loads(claude_cfg.read_text(encoding="utf-8"))
            self.assertEqual(cd["permissions"], {"allow": ["Read"]})
            self.assertEqual(len(cd["hooks"]["PreToolUse"]), 1)

            ad = json.loads(agy_cfg.read_text(encoding="utf-8"))
            self.assertIn("user-hook", ad)
            self.assertIn(install_hooks.AGY_HOOK_KEY, ad)

            with redirect_stdout(io.StringIO()):
                install_hooks.main(["uninstall", "--mode", "project", "--base", str(base)])

            self.assertEqual(json.loads(claude_cfg.read_text(encoding="utf-8")), {"permissions": {"allow": ["Read"]}})
            self.assertEqual(json.loads(agy_cfg.read_text(encoding="utf-8")), {"user-hook": {"Stop": []}})

    def test_uninstall_removes_empty_files_and_dirs(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "proj"
            base.mkdir()
            with redirect_stdout(io.StringIO()):
                install_hooks.main(["install", "--mode", "project", "--base", str(base),
                                    "--guard", "/x/guard_flow.py", "--tools", "claude,gemini"])
                install_hooks.main(["uninstall", "--mode", "project", "--base", str(base)])
            self.assertFalse((base / ".claude").exists())
            self.assertFalse((base / ".agents").exists())


class DoctorTest(unittest.TestCase):
    # TC2
    def test_doctor_reports_missing_and_present_checks(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_repo(Path(tmp) / "r", branch="main", factory=False)
            (repo / "README.md").write_text("hi\n", encoding="utf-8")
            old_cwd = os.getcwd()
            os.chdir(repo)
            try:
                fake_gh = mock.Mock(dry_run=False, side_effect=["owner/r", "", ""])
                ns = mock.Mock(base="main")
                res = gh_flow.cmd_doctor(ns, fake_gh)
                self.assertFalse(res["ok"])
                self.assertFalse(res["checks"]["factory_flow_workflow"])
                self.assertFalse(res["checks"]["no_commit_to_branch"])
                self.assertFalse(res["checks"]["agents_md_flow"])
                self.assertFalse(res["checks"]["branch_protection"])
                self.assertEqual(len(res["hints"]), 4)

                (repo / ".github/workflows").mkdir(parents=True)
                (repo / ".github/workflows/factory-flow.yml").write_text("name: factory-flow\n", encoding="utf-8")
                (repo / ".pre-commit-config.yaml").write_text("id: no-commit-to-branch\n", encoding="utf-8")
                (repo / "AGENTS.md").write_text(
                    "factory-github-flow\nA separate agent reviews every PR.\n", encoding="utf-8"
                )
                fake_gh2 = mock.Mock(
                    dry_run=False,
                    side_effect=["owner/r", json.dumps({"required_pull_request_reviews": {}}), "[]"],
                )
                res2 = gh_flow.cmd_doctor(ns, fake_gh2)
                self.assertTrue(res2["ok"])
                self.assertEqual(res2["hints"], [])
            finally:
                os.chdir(old_cwd)


if __name__ == "__main__":
    unittest.main()
