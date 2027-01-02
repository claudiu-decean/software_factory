"""Tests for 4-ring mandatory flow enforcement: factory-flow.yml, doctor, pre-commit, guard_flow, install_hooks."""
from __future__ import annotations

import io
import json
import os
import re
import shlex
import stat
import subprocess
import sys
import tempfile
import textwrap
import unittest
from contextlib import redirect_stderr, redirect_stdout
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


def _extract_workflow_script() -> str:
    wf = ROOT / "skills/factory-new-project/templates/common/.github/workflows/factory-flow.yml"
    text = wf.read_text(encoding="utf-8")
    match = re.search(r"python3 - <<'PY'\n(.*?)\n          PY", text, flags=re.S)
    assert match is not None, "embedded Python script not found in factory-flow.yml"
    return textwrap.dedent(match.group(1))


def _extract_pre_push_entry() -> list[str]:
    pc = ROOT / "skills/factory-new-project/templates/common/.pre-commit-config.yaml"
    text = pc.read_text(encoding="utf-8")
    match = re.search(r"id: factory-pre-push-guard.*?entry: (.+)", text, flags=re.S)
    assert match is not None, "factory-pre-push-guard entry not found"
    return shlex.split(match.group(1).splitlines()[0])


class WorkflowAndPreCommitTest(unittest.TestCase):
    def _run_wf(self, event: dict, reviews_stdout: str) -> subprocess.CompletedProcess:
        script = _extract_workflow_script()
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            event_path = tmp_path / "event.json"
            event_path.write_text(json.dumps(event), encoding="utf-8")
            fake_bin = tmp_path / "bin"
            fake_bin.mkdir()
            fake_gh = fake_bin / "gh"
            fake_gh.write_text(
                f"#!/usr/bin/env python3\nimport sys\nsys.stdout.write({reviews_stdout!r})\n",
                encoding="utf-8",
            )
            fake_gh.chmod(fake_gh.stat().st_mode | stat.S_IEXEC)
            env = dict(os.environ)
            env["PATH"] = f"{fake_bin}:{env.get('PATH', '')}"
            env["GITHUB_EVENT_PATH"] = str(event_path)
            env["REPO"] = "owner/repo"
            env["GH_TOKEN"] = "fake"
            return subprocess.run(
                [sys.executable, "-c", script], env=env, capture_output=True, text=True, check=False
            )

    # TC1
    def test_factory_flow_workflow_template_structure(self):
        wf = ROOT / "skills/factory-new-project/templates/common/.github/workflows/factory-flow.yml"
        self.assertTrue(wf.is_file())
        text = wf.read_text(encoding="utf-8")
        self.assertIn("pull_request:", text)
        self.assertIn("ready_for_review", text)
        self.assertIn("pull_request_review:", text)
        self.assertNotIn("uses:", text)
        self.assertIn("factory-agent-review verdict=", text)

    def test_factory_flow_embedded_script_enforces_all_rules(self):
        sha = "a" * 40
        mark_ok = "looks good\n<!-- factory-agent-review verdict=comment -->\n"
        mark_req = "fix this\n<!-- factory-agent-review verdict=request-changes -->\n"

        def pr_event(title="feat: add x", body="Closes #12", ref="feat/12-x", draft=False):
            return {
                "pull_request": {
                    "number": 12,
                    "title": title,
                    "body": body,
                    "draft": draft,
                    "head": {"ref": ref, "sha": sha},
                }
            }

        # Draft PR deferred.
        res = self._run_wf(pr_event(body="", ref="bad", draft=True), "[]")
        self.assertEqual(res.returncode, 0, res.stderr)

        # Ready-for-review PR without review fails.
        res = self._run_wf(pr_event(), "[]")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("No trusted factory-agent-review", res.stderr)

        # Paginated JSON arrays with trusted comment review pass.
        page1 = json.dumps([{"state": "COMMENTED", "author_association": "CONTRIBUTOR",
                             "body": mark_ok, "commit_id": sha}])
        page2 = json.dumps([{"state": "COMMENTED", "author_association": "OWNER",
                             "body": mark_ok, "commit_id": sha}])
        res = self._run_wf(pr_event(), page1 + "\n" + page2)
        self.assertEqual(res.returncode, 0, res.stderr)

        # DISMISSED review is ignored (must fail).
        dismissed = json.dumps([{"state": "DISMISSED", "author_association": "OWNER",
                                 "body": mark_ok, "commit_id": sha}])
        res = self._run_wf(pr_event(), dismissed)
        self.assertNotEqual(res.returncode, 0)

        # request-changes followed by comment on same SHA still fails.
        both = json.dumps([
            {"state": "COMMENTED", "author_association": "OWNER", "body": mark_req, "commit_id": sha},
            {"state": "COMMENTED", "author_association": "OWNER", "body": mark_ok, "commit_id": sha},
        ])
        res = self._run_wf(pr_event(), both)
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("requested changes", res.stderr)

        # chore: on chore/tidy passes without Closes #N; chore: on bad branch fails; chore!: needs issue.
        ok_rev = json.dumps([{"state": "COMMENTED", "author_association": "OWNER",
                              "body": mark_ok, "commit_id": sha}])
        self.assertEqual(self._run_wf(pr_event(title="chore: tidy", body="", ref="chore/tidy"), ok_rev).returncode, 0)
        self.assertNotEqual(self._run_wf(pr_event(title="chore:tidy", body="", ref="chore/tidy"), ok_rev).returncode, 0)
        self.assertNotEqual(self._run_wf(pr_event(title="chore: tidy", body="", ref="random"), ok_rev).returncode, 0)
        self.assertNotEqual(self._run_wf(pr_event(title="chore!: break", body="", ref="chore/b"), ok_rev).returncode, 0)

    # TC3
    def test_pre_commit_template_and_env_var_guard(self):
        pc = ROOT / "skills/factory-new-project/templates/common/.pre-commit-config.yaml"
        text = pc.read_text(encoding="utf-8")
        self.assertIn("no-commit-to-branch", text)
        self.assertIn("factory-pre-push-guard", text)
        self.assertIn("pre-push", text)

        cmd = _extract_pre_push_entry()
        self.assertNotIn(": ", " ".join(cmd))
        cmd[0] = sys.executable

        def run_guard(remote_branch: str, to_ref: str = "1" * 40, bypass: str = "") -> int:
            env = {k: v for k, v in os.environ.items() if k != "FACTORY_BYPASS_GUARD"}
            env["PRE_COMMIT_REMOTE_BRANCH"] = remote_branch
            env["PRE_COMMIT_TO_REF"] = to_ref
            if bypass:
                env["FACTORY_BYPASS_GUARD"] = bypass
            return subprocess.run(cmd, env=env, capture_output=True, text=True, check=False).returncode

        self.assertNotEqual(run_guard("refs/heads/main"), 0)
        self.assertNotEqual(run_guard("main"), 0)
        self.assertNotEqual(run_guard("refs/heads/perf/no-issue"), 0)
        self.assertEqual(run_guard("refs/heads/feat/33-flow"), 0)
        self.assertEqual(run_guard("refs/heads/chore/tidy"), 0)
        self.assertEqual(run_guard("refs/heads/perf/old", to_ref="0" * 40), 0)
        self.assertNotEqual(run_guard("refs/heads/main", to_ref="0" * 40), 0)
        self.assertEqual(run_guard("refs/heads/main", bypass="1"), 0)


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
        (self.repo_main / "gh_flow.py").mkdir()
        blocked = [
            (self.repo_main, "git push origin main"),
            (self.repo_feat, "git push origin +main"),
            (self.repo_feat, "git push origin +refs/heads/main"),
            (self.repo_feat, "git push origin HEAD:main"),
            (self.repo_feat, "git push origin HEAD:refs/heads/master"),
            (self.repo_feat, "git push origin --all"),
            (self.repo_feat, "git push origin --mirror"),
            (self.repo_feat, "git push --repo=origin main"),
            (self.repo_feat, "git push --repo origin main"),
            (self.repo_main, "git push"),
            (self.repo_main, "git -C gh_flow.py push origin main"),
            (self.repo_feat, "git push gh_flow.py main"),
            (self.repo_main, "env git push origin main"),
            (self.repo_main, "command git push origin main"),
            (self.repo_main, "true | git push origin main"),
            (self.repo_main, "(git push origin main)"),
            (self.repo_main, "git merge feat/12-demo"),
            (self.repo_main, "git merge --ff-only --no-ff origin/main"),
            (self.repo_feat, "gh pr merge 97 --squash"),
            (self.repo_feat, "gh -R owner/repo pr merge 97 --squash"),
            (self.repo_feat, "gh pr review 97 --approve"),
            (self.repo_feat, "gh pr review 97 -a"),
            (self.repo_feat, "gh pr review 97 -ca"),
            (self.repo_main, "git checkout -b perf/no-issue"),
            (self.repo_main, "git checkout -B perf/no-issue"),
            (self.repo_main, "git switch -c feat/no-issue"),
            (self.repo_main, "git switch -C feat/no-issue"),
            (self.repo_main, "git switch --create=feat/no-issue"),
            (self.repo_main, "FACTORY_BYPASS_GUARD=1 git push origin main"),
            (self.repo_main, "git status && git push origin main"),
        ]
        for cwd, cmd in blocked:
            reason = guard_flow.check_command(cmd, cwd)
            self.assertIsNotNone(reason, f"expected block for {cmd!r} in {cwd.name}")

    def test_allows_valid_flow_commands_and_plain_repos(self):
        allowed = [
            (self.repo_feat, "git push -u origin feat/12-demo"),
            (self.repo_feat, "python3 skills/factory-github-flow/scripts/gh_flow.py automerge 97"),
            (self.repo_feat, "skills/factory-github-flow/scripts/gh_flow.py review 97 --event comment"),
            (self.repo_feat, "gh pr merge 97 --disable-auto"),
            (self.repo_feat, "gh pr review 5 -b '-a'"),
            (self.repo_feat, "git push -- --all"),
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

    def test_bypass_env_and_file_edits_incl_symlink(self):
        target_main = str(self.repo_main / "src.py")
        (self.repo_main / "src.py").write_text("x\n", encoding="utf-8")
        target_feat = str(self.repo_feat / "src.py")
        self.assertIsNotNone(guard_flow.check_file_edit(target_main, self.repo_main))
        self.assertIsNone(guard_flow.check_file_edit(target_feat, self.repo_feat))
        self.assertIsNone(guard_flow.check_file_edit(str(self.repo_plain / "src.py"), self.repo_plain))
        link = self.repo_plain / "linked_src.py"
        link.symlink_to(self.repo_main / "src.py")
        self.assertIsNotNone(guard_flow.check_file_edit(str(link), self.repo_plain))
        with mock.patch.dict(os.environ, {"FACTORY_BYPASS_GUARD": "1"}):
            self.assertIsNone(guard_flow.check_command("git push origin main", self.repo_main))
            self.assertIsNone(guard_flow.check_file_edit(target_main, self.repo_main))

    def test_git_pre_push_mode_and_cli_exit_codes(self):
        zero = "0" * 40
        bad = ["refs/heads/main aaa refs/heads/main bbb"]
        self.assertIsNotNone(guard_flow.check_git_pre_push(bad))
        unlinked = ["refs/heads/perf/foo aaa refs/heads/perf/foo 111"]
        self.assertIsNotNone(guard_flow.check_git_pre_push(unlinked))
        delete_unlinked = [f"(delete) {zero} refs/heads/perf/old 111"]
        self.assertIsNone(guard_flow.check_git_pre_push(delete_unlinked))
        delete_main = [f"(delete) {zero} refs/heads/main 111"]
        self.assertIsNotNone(guard_flow.check_git_pre_push(delete_main))
        good = [
            "refs/heads/feat/33-flow aaa refs/heads/feat/33-flow 000",
            "refs/heads/chore/tidy aaa refs/heads/chore/tidy 000",
        ]
        self.assertIsNone(guard_flow.check_git_pre_push(good))

        script = str(ROOT / "skills/factory-github-flow/scripts/guard_flow.py")
        res_cmd = subprocess.run(
            [sys.executable, script, "--command", "git push origin main", "--cwd", str(self.repo_main)],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(res_cmd.returncode, 2)
        res_pp = subprocess.run(
            [sys.executable, script, "--git-pre-push"],
            input="refs/heads/main aaa refs/heads/main bbb\n",
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(res_pp.returncode, 1)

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


class InstallHooksTest(unittest.TestCase):
    # TC6
    def test_install_idempotent_separate_guards_and_clean_uninstall(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "My Project"
            claude_cfg = base / ".claude/settings.json"
            claude_cfg.parent.mkdir(parents=True)
            claude_cfg.write_text(json.dumps({"permissions": {"allow": ["Read"]}}), encoding="utf-8")

            agy_cfg = base / ".agents/hooks.json"
            agy_cfg.parent.mkdir(parents=True)
            agy_cfg.write_text(json.dumps({"user-hook": {"Stop": []}}), encoding="utf-8")

            c_guard = str(base / ".claude/guard_flow.py")
            a_guard = str(base / ".agents/guard_flow.py")
            with redirect_stdout(io.StringIO()):
                rc = install_hooks.main([
                    "install", "--mode", "project", "--base", str(base),
                    "--claude-guard", c_guard, "--agy-guard", a_guard, "--tools", "claude,gemini",
                ])
                self.assertEqual(rc, 0)
                rc = install_hooks.main([
                    "install", "--mode", "project", "--base", str(base),
                    "--claude-guard", c_guard, "--agy-guard", a_guard, "--tools", "claude,gemini",
                ])
                self.assertEqual(rc, 0)

            cd = json.loads(claude_cfg.read_text(encoding="utf-8"))
            self.assertEqual(cd["permissions"], {"allow": ["Read"]})
            self.assertEqual(len(cd["hooks"]["PreToolUse"]), 1)
            self.assertIn(shlex.quote(c_guard), cd["hooks"]["PreToolUse"][0]["hooks"][0]["command"])

            ad = json.loads(agy_cfg.read_text(encoding="utf-8"))
            self.assertIn("user-hook", ad)
            self.assertIn(shlex.quote(a_guard), ad[install_hooks.AGY_HOOK_KEY]["PreToolUse"][0]["hooks"][0]["command"])

            with redirect_stdout(io.StringIO()):
                install_hooks.main(["uninstall", "--mode", "project", "--base", str(base)])

            self.assertEqual(json.loads(claude_cfg.read_text(encoding="utf-8")), {"permissions": {"allow": ["Read"]}})
            self.assertEqual(json.loads(agy_cfg.read_text(encoding="utf-8")), {"user-hook": {"Stop": []}})

    def test_codex_only_does_not_create_agy_hooks_and_corrupt_json_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "proj"
            base.mkdir()
            with redirect_stdout(io.StringIO()):
                rc = install_hooks.main([
                    "install", "--mode", "project", "--base", str(base),
                    "--guard", "/x/guard_flow.py", "--tools", "codex,copilot",
                ])
            self.assertEqual(rc, 0)
            self.assertFalse((base / ".agents/hooks.json").exists())

            claude_cfg = base / ".claude/settings.json"
            claude_cfg.parent.mkdir(parents=True)
            claude_cfg.write_text("{bad json // comment\n", encoding="utf-8")
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as err:
                rc = install_hooks.main([
                    "install", "--mode", "project", "--base", str(base),
                    "--guard", "/x/guard_flow.py", "--tools", "claude",
                ])
            self.assertEqual(rc, 1)
            self.assertIn("leaving file untouched", err.getvalue())
            self.assertEqual(claude_cfg.read_text(encoding="utf-8"), "{bad json // comment\n")

    def test_global_mode_dry_run_and_install_sh_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            home.mkdir()
            repo = Path(tmp) / "My Repo"
            repo.mkdir()
            (repo / "pyproject.toml").write_text("[project]\nname='x'\n", encoding="utf-8")
            env = {k: v for k, v in os.environ.items() if k != "SOFTWARE_FACTORY_ROOT"}
            env["HOME"] = str(home)

            # --dry-run writes nothing
            with redirect_stdout(io.StringIO()):
                rc = install_hooks.main([
                    "install", "--mode", "global", "--base", str(home),
                    "--guard", "/x/guard_flow.py", "--tools", "gemini", "--dry-run",
                ])
            self.assertEqual(rc, 0)
            self.assertFalse((home / ".gemini/config/hooks.json").exists())

            # Real install.sh with spaces in path and uninstall.sh with missing manifest
            res = subprocess.run(
                ["bash", str(ROOT / "scripts/install.sh"), "--project", str(repo), "--tools", "claude,gemini"],
                env=env, capture_output=True, text=True, check=False,
            )
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertEqual(res.stdout.count("hook   "), 2)  # exactly once per tool, not inside place()
            self.assertTrue((repo / ".claude/settings.json").is_file())
            self.assertTrue((repo / ".agents/hooks.json").is_file())

            (repo / ".software-factory-manifest.txt").unlink()
            res = subprocess.run(
                ["bash", str(ROOT / "scripts/uninstall.sh"), "--project", str(repo)],
                env=env, capture_output=True, text=True, check=False,
            )
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertFalse((repo / ".claude/settings.json").exists())
            self.assertFalse((repo / ".agents/hooks.json").exists())


class DoctorTest(unittest.TestCase):
    # TC2
    def test_doctor_checks_commented_precommit_classic_and_rulesets(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_repo(Path(tmp) / "r", branch="main", factory=False)
            old_cwd = os.getcwd()
            os.chdir(repo)
            try:
                (repo / ".pre-commit-config.yaml").write_text(
                    "# id: no-commit-to-branch\n# id: factory-pre-push-guard\n", encoding="utf-8"
                )
                fake_gh = mock.Mock(
                    dry_run=False,
                    side_effect=[
                        "owner/r",
                        json.dumps({"required_pull_request_reviews": {}, "required_status_checks": {"contexts": ["ci"]}}),
                        "[]",
                    ],
                )
                ns = mock.Mock(base="main")
                res = gh_flow.cmd_doctor(ns, fake_gh)
                self.assertFalse(res["ok"])
                self.assertFalse(res["checks"]["no_commit_to_branch"])
                self.assertFalse(res["checks"]["pre_push_guard"])
                self.assertFalse(res["checks"]["branch_protection"])

                (repo / ".github/workflows").mkdir(parents=True)
                (repo / ".github/workflows/factory-flow.yml").write_text("name: factory-flow\n", encoding="utf-8")
                (repo / ".pre-commit-config.yaml").write_text(
                    "  - id: no-commit-to-branch\n  - id: factory-pre-push-guard\n", encoding="utf-8"
                )
                (repo / "AGENTS.md").write_text(
                    "factory-github-flow\nA separate agent reviews every PR.\n", encoding="utf-8"
                )
                ruleset = json.dumps([
                    {"type": "pull_request"},
                    {"type": "required_status_checks",
                     "parameters": {"required_status_checks": [{"context": "factory-flow"}]}},
                ])
                fake_gh2 = mock.Mock(dry_run=False, side_effect=["owner/r", "", ruleset])
                res2 = gh_flow.cmd_doctor(ns, fake_gh2)
                self.assertTrue(res2["ok"])
                self.assertEqual(res2["hints"], [])

                fake_dry = mock.Mock(dry_run=True, return_value="owner/r")
                res3 = gh_flow.cmd_doctor(ns, fake_dry)
                self.assertTrue(res3["ok"])
            finally:
                os.chdir(old_cwd)


if __name__ == "__main__":
    unittest.main()
