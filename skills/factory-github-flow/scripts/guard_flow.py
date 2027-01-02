#!/usr/bin/env python3
"""PreToolUse / CLI / pre-push guard for the mandatory software factory flow (stdlib only, Python 3.9+).

Modes:
  guard_flow.py                  Read Antigravity or Claude Code PreToolUse JSON from stdin.
  guard_flow.py --command CMD    Check a single shell command string (exit 2 if blocked).
  guard_flow.py --git-pre-push   Check git pre-push ref lines on stdin (exit 1 if blocked).

Escape hatch: set FACTORY_BYPASS_GUARD=1 to allow a blocked action explicitly.
Only enforces inside git repositories whose AGENTS.md mentions factory-github-flow or
factory-workflow (pass --strict to enforce everywhere).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

PROTECTED = ("main", "master")
LINKED_OR_CHORE_RE = re.compile(
    r"^(?:[a-z]+/[0-9]+-[a-z0-9._-]+|(?:chore|docs)/[a-z0-9._-]+)$"
)
EDIT_TOOLS = frozenset({"write_file", "edit_file", "Edit", "Write", "MultiEdit"})
SHELL_TOOLS = frozenset({"run_command", "Bash"})


def _git(cwd: str | Path, *args: str) -> str:
    try:
        res = subprocess.run(
            ["git", "-C", str(cwd), *args],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return res.stdout.strip() if res.returncode == 0 else ""


def _repo_root(cwd: str | Path) -> Path | None:
    top = _git(cwd, "rev-parse", "--show-toplevel")
    return Path(top) if top else None


def _current_branch(cwd: str | Path) -> str:
    return _git(cwd, "branch", "--show-current")


def _is_factory_repo(root: Path | None) -> bool:
    if root is None:
        return False
    agents = root / "AGENTS.md"
    if not agents.is_file():
        return False
    try:
        text = agents.read_text(encoding="utf-8")
    except OSError:
        return False
    return "factory-github-flow" in text or "factory-workflow" in text


def _split_segments(cmd: str) -> list[str]:
    """Split a shell command on &&, ||, ;, or newline while respecting quotes."""
    parts: list[str] = []
    buf: list[str] = []
    quote: str | None = None
    i = 0
    n = len(cmd)
    while i < n:
        ch = cmd[i]
        if quote:
            buf.append(ch)
            if ch == "\\" and quote == '"' and i + 1 < n:
                buf.append(cmd[i + 1])
                i += 2
                continue
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch in ("'", '"'):
            quote = ch
            buf.append(ch)
            i += 1
            continue
        if ch == "\\" and i + 1 < n:
            buf.append(ch)
            buf.append(cmd[i + 1])
            i += 2
            continue
        if cmd[i:i + 2] in ("&&", "||"):
            seg = "".join(buf).strip()
            if seg:
                parts.append(seg)
            buf = []
            i += 2
            continue
        if ch in (";", "\n"):
            seg = "".join(buf).strip()
            if seg:
                parts.append(seg)
            buf = []
            i += 1
            continue
        buf.append(ch)
        i += 1
    seg = "".join(buf).strip()
    if seg:
        parts.append(seg)
    return parts


def _strip_env_prefix(tokens: list[str]) -> list[str]:
    i = 0
    while i < len(tokens) and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tokens[i]):
        i += 1
    return tokens[i:]


def _extract_git_cwd_and_args(tokens: list[str], base_cwd: Path) -> tuple[Path, list[str]]:
    """Strip leading git flags like -C <dir> and return (effective_cwd, subcmd_args)."""
    cwd = base_cwd
    i = 1
    while i < len(tokens):
        tok = tokens[i]
        if tok == "-C" and i + 1 < len(tokens):
            cwd = Path(tokens[i + 1]) if Path(tokens[i + 1]).is_absolute() else base_cwd / tokens[i + 1]
            i += 2
        elif tok in ("-c", "--git-dir", "--work-tree") and i + 1 < len(tokens):
            i += 2
        elif tok.startswith("-"):
            i += 1
        else:
            break
    return cwd, tokens[i:]


def _is_protected_ref(ref: str) -> bool:
    name = ref.split(":")[-1]
    if name.startswith("refs/heads/"):
        name = name[len("refs/heads/"):]
    return name in PROTECTED


def check_command(cmd: str, cwd: str | Path, *, strict: bool = False) -> str | None:
    """Return a denial reason if `cmd` bypasses the factory flow, else None."""
    if os.environ.get("FACTORY_BYPASS_GUARD") == "1":
        return None
    cur_cwd = Path(cwd) if cwd else Path.cwd()
    for segment in _split_segments(cmd):
        try:
            tokens = shlex.split(segment)
        except ValueError:
            continue
        tokens = _strip_env_prefix(tokens)
        if not tokens:
            continue
        # Never block gh_flow.py itself.
        if any(Path(t).name == "gh_flow.py" for t in tokens[:3]):
            continue
        exe = Path(tokens[0]).name

        if exe == "cd" and len(tokens) >= 2:
            target = Path(os.path.expanduser(tokens[1]))
            cur_cwd = target if target.is_absolute() else (cur_cwd / target).resolve()
            continue

        if exe == "git":
            eff_cwd, args = _extract_git_cwd_and_args(tokens, cur_cwd)
            if not args:
                continue
            root = _repo_root(eff_cwd)
            if not strict and not _is_factory_repo(root):
                continue
            sub = args[0]
            rest = args[1:]
            branch = _current_branch(eff_cwd)

            if sub == "push":
                positionals = [a for a in rest if not a.startswith("-")]
                refs = positionals[1:] if len(positionals) >= 2 else []
                if any(_is_protected_ref(r) for r in refs):
                    return (
                        "Blocked by factory-flow guard: never push directly to main/master. "
                        "Use a linked branch and open a PR with `gh_flow.py pr`."
                    )
                if not refs and branch in PROTECTED:
                    return (
                        f"Blocked by factory-flow guard: refusing bare `git push` while on '{branch}'. "
                        "Push a linked branch and open a PR with `gh_flow.py pr`."
                    )

            elif sub == "merge" and branch in PROTECTED:
                is_ff_only = "--ff-only" in rest
                targets = [a for a in rest if not a.startswith("-")]
                is_origin_sync = bool(targets) and all(
                    t in ("origin/main", "origin/master", "FETCH_HEAD") for t in targets
                )
                if not (is_ff_only and is_origin_sync):
                    return (
                        f"Blocked by factory-flow guard: never merge locally into '{branch}'. "
                        "Open a PR via `factory-github-flow` (`gh_flow.py pr` -> review -> `gh_flow.py automerge`)."
                    )

            elif sub == "checkout" and "-b" in rest:
                idx = rest.index("-b")
                if idx + 1 < len(rest):
                    new_br = rest[idx + 1]
                    if not LINKED_OR_CHORE_RE.match(new_br):
                        return (
                            f"Blocked by factory-flow guard: branch '{new_br}' has no issue number. "
                            "Use `gh_flow.py branch` (`gh issue develop`), or prefix with `chore/` or `docs/`."
                        )

            elif sub == "switch" and ("-c" in rest or "--create" in rest):
                flag = "-c" if "-c" in rest else "--create"
                idx = rest.index(flag)
                if idx + 1 < len(rest):
                    new_br = rest[idx + 1]
                    if not LINKED_OR_CHORE_RE.match(new_br):
                        return (
                            f"Blocked by factory-flow guard: branch '{new_br}' has no issue number. "
                            "Use `gh_flow.py branch` (`gh issue develop`), or prefix with `chore/` or `docs/`."
                        )

        elif exe == "gh" and len(tokens) >= 3 and tokens[1] == "pr":
            root = _repo_root(cur_cwd)
            if not strict and not _is_factory_repo(root):
                continue
            action = tokens[2]
            rest = tokens[3:]
            if action == "merge" and "--disable-auto" not in rest:
                return (
                    "Blocked by factory-flow guard: never run `gh pr merge` directly "
                    "(it skips the mandatory agent review check). "
                    "Use `gh_flow.py review` followed by `gh_flow.py automerge <pr>`."
                )
            if action == "review" and ("--approve" in rest or "-a" in rest):
                return (
                    "Blocked by factory-flow guard: agents never approve PRs. "
                    "Post reviews with `gh_flow.py review --event comment|request-changes`."
                )
    return None


def check_file_edit(target_path: str, cwd: str | Path, *, strict: bool = False) -> str | None:
    """Block file edits directly inside a factory repo checked out on main/master."""
    if os.environ.get("FACTORY_BYPASS_GUARD") == "1":
        return None
    if not target_path:
        return None
    p = Path(target_path)
    if not p.is_absolute():
        p = Path(cwd) / p
    check_dir = p.parent
    while not check_dir.exists() and check_dir != check_dir.parent:
        check_dir = check_dir.parent
    root = _repo_root(check_dir)
    if root is None:
        return None
    if not strict and not _is_factory_repo(root):
        return None
    branch = _current_branch(check_dir)
    if branch in PROTECTED:
        return (
            f"Blocked by factory-flow guard: refusing to edit files directly on '{branch}' in {root.name}. "
            "Start in a worktree or linked branch via `factory-github-flow` first."
        )
    return None


def check_git_pre_push(lines: list[str]) -> str | None:
    """Inspect git pre-push stdin lines: '<local_ref> <local_sha> <remote_ref> <remote_sha>'."""
    if os.environ.get("FACTORY_BYPASS_GUARD") == "1":
        return None
    bad: list[str] = []
    for line in lines:
        parts = line.split()
        if len(parts) < 3:
            continue
        remote_ref = parts[2]
        if remote_ref in ("refs/heads/main", "refs/heads/master"):
            bad.append(f"{remote_ref} (direct push to protected branch)")
        elif remote_ref.startswith("refs/heads/"):
            short = remote_ref[len("refs/heads/"):]
            if not LINKED_OR_CHORE_RE.match(short):
                bad.append(f"{short} (must match <type>/<id>-<slug>, chore/*, or docs/*)")
    if bad:
        return "Blocked by factory pre-push guard: " + ", ".join(bad)
    return None


def _handle_hook_json(raw: str, *, strict: bool = False) -> tuple[int, str, str]:
    """Return (exit_code, stdout, stderr) for Antigravity or Claude Code PreToolUse JSON."""
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except ValueError:
        return 0, "", ""
    if not isinstance(payload, dict):
        return 0, "", ""

    cwd = payload.get("cwd") or os.getcwd()
    # Antigravity schema (camelCase)
    if "toolCall" in payload and isinstance(payload["toolCall"], dict):
        tc = payload["toolCall"]
        name = str(tc.get("name") or "")
        args = tc.get("args") if isinstance(tc.get("args"), dict) else {}
        reason: str | None = None
        if name in SHELL_TOOLS:
            reason = check_command(str(args.get("CommandLine") or ""), cwd, strict=strict)
        elif name in EDIT_TOOLS:
            target = str(args.get("Path") or args.get("TargetFile") or args.get("file_path") or "")
            reason = check_file_edit(target, cwd, strict=strict)
        if reason:
            return 0, json.dumps({"decision": "deny", "reason": reason}), ""
        return 0, "{}", ""

    # Claude Code schema (snake_case)
    if "tool_name" in payload:
        name = str(payload.get("tool_name") or "")
        inp = payload.get("tool_input") if isinstance(payload.get("tool_input"), dict) else {}
        reason = None
        if name in SHELL_TOOLS:
            reason = check_command(str(inp.get("command") or ""), cwd, strict=strict)
        elif name in EDIT_TOOLS:
            target = str(inp.get("file_path") or inp.get("path") or "")
            reason = check_file_edit(target, cwd, strict=strict)
        if reason:
            return 2, "", reason + "\n"
        return 0, "", ""

    return 0, "", ""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--command", help="Check a single shell command string")
    ap.add_argument("--cwd", default=None, help="Working directory for --command")
    ap.add_argument("--git-pre-push", action="store_true", help="Check git pre-push stdin lines")
    ap.add_argument("--strict", action="store_true", help="Enforce even outside factory repos")
    args = ap.parse_args(argv)

    if args.git_pre_push:
        reason = check_git_pre_push(sys.stdin.read().splitlines())
        if reason:
            print(reason, file=sys.stderr)
            return 1
        return 0

    if args.command is not None:
        reason = check_command(args.command, args.cwd or os.getcwd(), strict=args.strict)
        if reason:
            print(reason, file=sys.stderr)
            return 2
        return 0

    code, out, err = _handle_hook_json(sys.stdin.read(), strict=args.strict)
    if out:
        print(out)
    if err:
        sys.stderr.write(err)
    return code


if __name__ == "__main__":
    sys.exit(main())
