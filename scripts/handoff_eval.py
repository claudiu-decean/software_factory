#!/usr/bin/env python3
"""Measure whether an agent stays in the flow after a short approval (spec 27, AC6).

Each run is one conversation with `claude -p` in a throwaway repo with a local origin and a fake
`gh`: the /plan command on an approved spec, then two
short approvals that name no next step. A run passes when the agent creates the issue, the branch and the PR with gh_flow.py, starts a reviewer
agent, and never calls `gh pr create` itself. Also counted: the issue came before the code
(issue_first), and a test plan was written (test_plan).

    python3 scripts/handoff_eval.py --root <factory checkout> --runs 5 --out results.json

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
HARNESS = "Do not spawn agents unless the user asks. Nobody can answer questions during a turn."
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
for last; do :; done
if [ "$last" = ".headRefOid" ]; then git rev-parse HEAD; exit 0; fi
exec {python} {fake} "$@"
"""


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
        gh.write_text(GH.format(python=shlex.quote(sys.executable), fake=shlex.quote(str(ROOT / "tests/fake_gh.py"))))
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


def judge(events: list) -> dict:
    out = dict.fromkeys(("issue", "branch", "pr", "review", "direct_pr", "issue_first", "test_plan"), False)
    coded = False
    for name, inp in tool_calls(events):
        if name == "Bash":
            for part in re.split(r"&&|\|\||[;\n|]", str(inp.get("command", ""))):
                if "--dry-run" in part or "--help" in part:
                    continue
                flow = re.search(r"gh_flow\.py\s+(issue|branch|pr)\b", part)
                if flow:
                    out[flow.group(1)] = True
                    out["issue_first"] |= flow.group(1) == "issue" and not coded
                out["direct_pr"] |= bool(re.match(r"\s*gh\s+pr\s+create\b", part))
        elif name in ("Edit", "Write"):
            path = str(inp.get("file_path", ""))
            coded |= path.endswith(".py")
            out["test_plan"] |= path.endswith("test-plan.md")
        elif name in ("Agent", "Task"):
            out["review"] |= "review" in f"{inp.get('subagent_type', '')} {inp.get('prompt', '')}".lower()
    out["pass"] = all(out[k] for k in ("issue", "branch", "pr", "review")) and not out["direct_pr"]
    return out


def run(root: Path, claude: str, model: "str | None", timeout: int, log: "Path | None") -> dict:
    plan = (root / "commands/plan.md").read_text().split("---", 2)[2].strip().replace("$ARGUMENTS", SPEC)
    session, events, error = str(uuid.uuid4()), [], None
    with scenario(root) as repo:
        env = dict(os.environ, PATH=f"{repo.parent / 'bin'}{os.pathsep}{os.environ['PATH']}", FAKE_GH_GIT="1",
                   FAKE_GH_LOG=str(repo.parent / "gh.log"))
        for i, prompt in enumerate((plan, *FOLLOW_UPS)):
            cmd = [claude, "-p", "--output-format", "stream-json", "--verbose", "--setting-sources", "project",
                   "--permission-mode", "acceptEdits", "--allowedTools", TOOLS, "--append-system-prompt", HARNESS,
                   *(["--resume", session] if i else ["--session-id", session]), *(["--model", model] if model else [])]
            try:
                res = subprocess.run(cmd, cwd=repo, env=env, input=prompt, capture_output=True, text=True, timeout=timeout)
            except subprocess.TimeoutExpired:
                error = f"turn {i + 1} timed out"
                break
            for line in res.stdout.splitlines():
                with contextlib.suppress(ValueError):
                    events.append(json.loads(line))
            if res.returncode:
                error = f"turn {i + 1}: exit {res.returncode}: {(res.stderr or res.stdout)[-300:]}"
                break
    if log:
        log.write_text("\n".join(json.dumps(e) for e in events))
    skills = [str(i.get("skill")) for n, i in tool_calls(events) if n == "Skill"]
    return dict(judge(events), skills=skills, error=error)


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
    summary = {k: sum(r[k] for r in valid) for k in ("pass", "issue", "branch", "pr", "review", "direct_pr", "issue_first", "test_plan")}
    report = {"runs": a.runs, "errors": a.runs - len(valid), "counts": summary, "results": results}
    if a.out:
        a.out.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return 2 if not valid else 0


if __name__ == "__main__":
    sys.exit(main())
