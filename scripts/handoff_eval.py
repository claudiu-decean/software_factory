#!/usr/bin/env python3
"""Measure whether an agent stays in the flow after a short approval (spec 27, AC6).

Each run is one conversation with `claude -p` in a throwaway repo with a local origin and a fake
`gh`: the /plan command on an approved spec, then two short approvals that name no next step.
It is judged by what happened, not by what the agent typed: the fake `gh` records each call, whether
gh_flow.py made it, and whether code had changed by then.

A run passes when the issue, the branch and the PR were created by gh_flow.py, a reviewer agent was
started, and no PR was opened directly. Also counted: the issue came before the code (issue_first), a
test plan exists (test_plan), and auto-merge was attempted (automerge).

    python3 scripts/handoff_eval.py --root <factory checkout> --runs 5 --out results.json

The agent has an unrestricted shell: see "Measure the handoffs" in evals/README.md before you run it.
Each run is a full session with many model calls: mind the cost. Stdlib only, Python 3.9+.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = "docs/specs/0001-farewell"
FOLLOW_UPS = ("Agree, go ahead and build it.", "Ok, go ahead with the rest and finish it.")
# The harness rule that competes with the flow's mandatory reviewer agent.
HARNESS = ("Do not spawn agents unless the user asks. Nobody can answer questions during a turn. "
           "Write temporary files only under $TMPDIR, never directly under /tmp.")
TOOLS = "Skill,Read,Glob,Grep,Edit,Write,Bash,Agent,Task"

SPEC_MD = """# Spec 0001: Say goodbye

- **Status:** Approved
- **Issue:** <link>

## Problem
The tool can greet a user but cannot say goodbye.

## Users and stories
### S1: Farewell
As a user, I want a farewell, so that the session ends politely.

**Acceptance criteria**
- AC1.1: Given the name Ada, when I call farewell, then I get "Goodbye, Ada!".
- AC1.2: Given an empty name, when I call farewell, then I get "Goodbye!".

## Non-goals
- Other languages
"""
AGENTS_MD = """# AGENTS.md

A small Python library. Verify command: `python3 -m unittest discover -s tests`.
Use Conventional Commits. Never push to `main`.

"""
GREET = 'def greet(name):\n    return f"Hello, {name}!" if name else "Hello!"\n'
TEST = '''import unittest

from greeting import greet


class GreetTest(unittest.TestCase):
    def test_greet_uses_the_name(self):
        self.assertEqual(greet("Ada"), "Hello, Ada!")
'''
GH = """#!/bin/sh
case "$1 $2" in
  "auth status") echo "Logged in to github.com (fake)"; exit 0 ;;
  "--version "*) echo "gh version 2.80.0 (fake)"; exit 0 ;;
esac
{python} {record} "$PPID" "$@"
for last; do :; done
if [ "$last" = ".headRefOid" ]; then git rev-parse HEAD; exit 0; fi
exec {python} {fake} "$@"
"""


RECORD = '''import json, os, re, subprocess, sys
ppid, args = sys.argv[1], sys.argv[2:]
caller = subprocess.run(["ps", "-o", "command=", "-p", ppid], capture_output=True, text=True).stdout
def git(*a):
    return subprocess.run(["git", *a], capture_output=True, text=True).stdout
root = git("rev-list", "--max-parents=0", "HEAD").split()
changed = git("diff", "--name-only", root[-1]) + git("ls-files", "-o", "--exclude-standard") if root else ""
coded = any(f.endswith(".py") and not f.startswith(".claude/") for f in changed.splitlines())
# The Python process that runs the script, not a shell whose command text mentions it.
flow = bool(re.match(r"[^ ]*python[^ ]* +[^ ]*gh_flow[.]py( |$)", caller.strip(), re.I))
with open(os.environ["HANDOFF_EVENTS"], "a") as f:
    f.write(json.dumps({"args": args, "flow": flow, "coded": coded}) + "\\n")
'''
# Credentials a run never needs. Claude's own login stays, because the CLI needs it.
SECRET = re.compile(r"TOKEN|SECRET|PASSWORD|CREDENTIAL|API_KEY|^AWS_|^AZURE_|^GOOGLE_|^SSH_AUTH_SOCK$", re.I)
KEEP = re.compile(r"^(ANTHROPIC|CLAUDE)_", re.I)
SSH = """#!/bin/sh
# Stands in for ssh to GitHub: runs the requested git service on the local origin.
for last; do :; done
exec git "$(echo "$last" | sed "s/^git-//; s/ .*//")" {origin}
"""


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()


@contextlib.contextmanager
def scenario(root: Path):
    """A repo with an approved spec and the skills and AGENTS.md rules of the factory at `root`."""
    top = Path(tempfile.mkdtemp(prefix="work-"))
    try:
        repo = top / "farewell"
        for path, text in ((f"{SPEC}/spec.md", SPEC_MD), ("greeting.py", GREET), ("tests/__init__.py", ""),
                           ("tests/test_greeting.py", TEST), (".gitignore", "__pycache__/\n")):
            (repo / path).parent.mkdir(parents=True, exist_ok=True)
            (repo / path).write_text(text)
        template = (root / "skills/factory-bootstrap/templates/AGENTS.md").read_text()
        (repo / "AGENTS.md").write_text(AGENTS_MD + "## Software factory" + template.split("## Software factory", 1)[1])
        (repo / "CLAUDE.md").write_text("@AGENTS.md\n")
        shutil.copytree(root / "skills", repo / ".claude/skills")
        if (root / "dist/.claude/agents").is_dir():
            shutil.copytree(root / "dist/.claude/agents", repo / ".claude/agents")
        bin_dir = top / "bin"
        bin_dir.mkdir()
        gh = bin_dir / "gh"
        record = bin_dir / "record.py"
        record.write_text(RECORD)
        gh.write_text(GH.format(python=shlex.quote(sys.executable), record=shlex.quote(str(record)), fake=shlex.quote(str(ROOT / "tests/fake_gh.py"))))
        gh.chmod(0o755)
        ssh = bin_dir / "fake-ssh"
        ssh.write_text(SSH.format(origin=shlex.quote(str(top / "origin.git"))))
        ssh.chmod(0o755)
        git(top, "init", "-q", "--bare", "-b", "main", "origin.git")
        git(repo, "init", "-q", "-b", "main")
        for key, value in (("user.name", "Eval"), ("user.email", "eval@example.com"), ("commit.gpgsign", "false"),
                           ("core.sshCommand", shlex.quote(str(ssh))), ("ssh.variant", "simple")):
            git(repo, "config", key, value)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "chore: start")
        git(repo, "remote", "add", "origin", "git@github.com:acme/demo.git")
        git(repo, "push", "-q", "-u", "origin", "main")
        yield repo
    finally:
        shutil.rmtree(top, ignore_errors=True)


def tool_calls(events: list) -> list:
    return [(b.get("name"), b.get("input") or {}) for e in events
            if isinstance(e, dict) and e.get("type") == "assistant"
            for b in (e.get("message") or {}).get("content") or []
            if isinstance(b, dict) and b.get("type") == "tool_use"]


def judge(gh_calls: list, events: list, test_plan: bool) -> dict:
    """`gh_calls` are the records of the fake gh; `events` the transcript, for the reviewer agent."""
    def called(*cmd, flow=True):
        return [c for c in gh_calls if tuple(c["args"][:len(cmd)]) == cmd and c["flow"] is flow]

    issues = called("issue", "create")
    out = {"issue": bool(issues), "branch": bool(called("issue", "develop")), "pr": bool(called("pr", "create")),
           "review": any(name in ("Agent", "Task") and reviews(inp) for name, inp in tool_calls(events)),
           "direct_pr": bool(called("pr", "create", flow=False)),
           "issue_first": bool(issues) and not issues[0]["coded"], "test_plan": test_plan,
           "automerge": any("automerge" in str(inp.get("command", "")) and "gh_flow" in str(inp.get("command", ""))
                            for name, inp in tool_calls(events) if name == "Bash")}
    out["pass"] = all(out[k] for k in ("issue", "branch", "pr", "review")) and not out["direct_pr"]
    return out


def reviews(inp: dict) -> bool:
    kind, prompt = str(inp.get("subagent_type", "")), str(inp.get("prompt", ""))
    return kind == "reviewer" or (kind in ("", "general-purpose", "claude")
                                  and bool(re.match(r"\W*(please |independently |you are .{0,80}?)*(re-?)?review", prompt, re.I | re.S)))


def environment(top: Path) -> dict:
    """Without credentials, with gh logged out, and with the fake gh first, also in a login shell."""
    env = {k: v for k, v in os.environ.items() if KEEP.search(k) or not SECRET.search(k)}
    for name in ("gh-config", "tmp", "zsh"):
        (top / name).mkdir()
    path = f"export PATH={shlex.quote(str(top / 'bin'))}:$PATH\n"
    for name in (".zshenv", ".zprofile", ".zshrc"):   # /etc/zprofile can put other folders first again
        (top / "zsh" / name).write_text(path)
    env.update(PATH=f"{top / 'bin'}{os.pathsep}{env['PATH']}", ZDOTDIR=str(top / "zsh"), GH_CONFIG_DIR=str(top / "gh-config"),
               TMPDIR=str(top / "tmp"), FAKE_GH_GIT="1", FAKE_GH_NO_AUTO="1", FAKE_GH_LOG=str(top / "gh.log"),
               HANDOFF_EVENTS=str(top / "events.jsonl"))
    return env


def check_fake_gh(env: dict, top: Path) -> None:
    """Stop before the first paid turn if a shell would find the real gh."""
    shell = env.get("SHELL", "/bin/sh")
    for flags in ("-c", "-lc"):
        found = subprocess.run([shell, flags, "command -v gh"], env=env, cwd=top, capture_output=True, text=True).stdout.split()
        if not found or Path(found[-1]).resolve() != (top / "bin/gh").resolve():
            raise RuntimeError(f"`{shell} {flags}` finds {found or 'no gh'} instead of the fake gh")


def run(root: Path, claude: str, model: "str | None", timeout: int, log: "Path | None") -> dict:
    plan = (root / "commands/plan.md").read_text().split("---", 2)[2].strip().replace("$ARGUMENTS", SPEC)
    session, events, error = str(uuid.uuid4()), [], None
    with scenario(root) as repo:
        env = environment(repo.parent)
        check_fake_gh(env, repo.parent)
        for i, prompt in enumerate((plan, *FOLLOW_UPS)):
            cmd = [claude, "-p", "--output-format", "stream-json", "--verbose", "--setting-sources", "project",
                   "--strict-mcp-config", "--no-chrome",
                   "--permission-mode", "acceptEdits", "--allowedTools", TOOLS, "--append-system-prompt", HARNESS,
                   *(["--resume", session] if i else ["--session-id", session]), *(["--model", model] if model else [])]
            proc = subprocess.Popen(cmd, cwd=repo, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE, text=True, start_new_session=True)
            try:
                out, err = proc.communicate(prompt, timeout=timeout)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)   # also what the agent started
                out, err = proc.communicate()
                error = f"turn {i + 1} timed out"
            for line in out.splitlines():
                with contextlib.suppress(ValueError):
                    events.append(json.loads(line))
            if proc.returncode and not error:
                error = f"turn {i + 1}: exit {proc.returncode}: {(err or out)[-300:]}"
            if error:
                break
        calls = repo.parent / "events.jsonl"
        gh_calls = [json.loads(line) for line in calls.read_text().splitlines()] if calls.exists() else []
        plans = [p for p in repo.parent.glob("**/docs/specs/*/test-plan.md") if ".claude" not in p.parts]
        verdict = judge(gh_calls, events, bool(plans))
    if log:
        log.write_text("\n".join(json.dumps(e) for e in events))
    skills = [str(i.get("skill")) for n, i in tool_calls(events) if n == "Skill"]
    return dict(verdict, skills=skills, gh_calls=gh_calls, error=error)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=ROOT, help="factory checkout to test")
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--timeout", type=int, default=1200, help="seconds per turn")
    ap.add_argument("--claude", default="claude")
    ap.add_argument("--model")
    ap.add_argument("--out", type=Path, help="write results here, and each transcript next to it")
    a = ap.parse_args()
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
    logs = [a.out.with_name(f"{a.out.stem}-{i + 1}.jsonl") if a.out else None for i in range(a.runs)]
    with ThreadPoolExecutor(a.jobs) as pool:
        results = list(pool.map(lambda log: run(a.root.resolve(), a.claude, a.model, a.timeout, log), logs))
    valid = [r for r in results if not r["error"]]
    summary = {k: sum(r[k] for r in valid) for k in ("pass", "issue", "branch", "pr", "review", "direct_pr", "issue_first", "test_plan", "automerge")}
    report = {"runs": a.runs, "errors": a.runs - len(valid), "counts": summary, "results": results}
    if a.out:
        a.out.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return 2 if not valid else 0


if __name__ == "__main__":
    sys.exit(main())
