#!/usr/bin/env python3
"""PreToolUse / CLI / pre-push guard for the mandatory software factory flow (stdlib only, Python 3.9+).

Modes:
  guard_flow.py                  Read Antigravity or Claude Code PreToolUse JSON from stdin.
  guard_flow.py --command CMD    Check a single shell command string (exit 2 if blocked).
  guard_flow.py --git-pre-push   Check git pre-push ref lines on stdin (exit 1 if blocked).

Escape hatch: export FACTORY_BYPASS_GUARD=1 in the parent environment to allow a blocked action
(inline `FACTORY_BYPASS_GUARD=1 git ...` prefixes are stripped and intentionally ignored).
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
ZERO_SHA = "0" * 40
LINKED_OR_CHORE_RE = re.compile(
    r"^(?:[a-z]+/[0-9]+-[a-z0-9._-]+|(?:chore|docs)/[a-z0-9._-]+)$"
)
EDIT_TOOLS = frozenset({"write_file", "edit_file", "Edit", "Write", "MultiEdit"})
SHELL_TOOLS = frozenset({"run_command", "Bash"})
_PY_VALUE_FLAGS = frozenset({"-X", "-W", "--check-hash-based-pycs"})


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
    """Split a shell command on &&, ||, |, ;, or newline while respecting quotes."""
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
        if ch in (";", "\n", "|"):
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


def _strip_wrappers(tokens: list[str]) -> list[str]:
    """Strip leading KEY=VAL env prefixes and simple `env` / `command` wrappers."""
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tok):
            i += 1
            continue
        name = Path(tok).name
        if name == "env":
            i += 1
            while i < len(tokens):
                et = tokens[i]
                if et in ("-i", "-0", "--ignore-environment", "--null"):
                    i += 1
                elif et in ("-u", "--unset", "-C", "--chdir") and i + 1 < len(tokens):
                    i += 2
                elif et.startswith("--unset=") or et.startswith("--chdir="):
                    i += 1
                elif re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", et):
                    i += 1
                else:
                    break
            continue
        if name == "command":
            i += 1
            while i < len(tokens) and tokens[i] in ("-p", "--"):
                i += 1
            continue
        break
    return tokens[i:]


def _is_gh_flow_invocation(tokens: list[str]) -> bool:
    """True only when executing gh_flow.py directly or via python*."""
    if not tokens:
        return False
    exe = Path(tokens[0]).name
    if exe == "gh_flow.py":
        return True
    if exe.startswith("python"):
        i = 1
        while i < len(tokens):
            tok = tokens[i]
            if tok == "-c" or tok == "-m":
                return False
            if tok in _PY_VALUE_FLAGS and i + 1 < len(tokens):
                i += 2
                continue
            if tok.startswith("-"):
                i += 1
                continue
            return Path(tok).name == "gh_flow.py"
    return False


def _extract_git_cwd_and_args(tokens: list[str], base_cwd: Path) -> tuple[Path, list[str]]:
    """Strip leading git flags like -C <dir> / -C=<dir> and return (effective_cwd, subcmd_args)."""
    cwd = base_cwd
    i = 1
    while i < len(tokens):
        tok = tokens[i]
        if tok == "-C" and i + 1 < len(tokens):
            target = Path(tokens[i + 1])
            cwd = target if target.is_absolute() else base_cwd / target
            i += 2
        elif tok.startswith("-C="):
            target = Path(tok[3:])
            cwd = target if target.is_absolute() else base_cwd / target
            i += 1
        elif tok in ("-c", "--git-dir", "--work-tree") and i + 1 < len(tokens):
            i += 2
        elif tok.startswith(("--git-dir=", "--work-tree=")):
            i += 1
        elif tok.startswith("-"):
            i += 1
        else:
            break
    return cwd, tokens[i:]


def _strip_gh_global_flags(tokens: list[str]) -> list[str]:
    """Skip global gh flags like -R owner/repo or --repo=owner/repo after `gh`."""
    i = 1
    while i < len(tokens):
        tok = tokens[i]
        if tok in ("-R", "--repo", "--hostname") and i + 1 < len(tokens):
            i += 2
        elif tok.startswith(("--repo=", "--hostname=")):
            i += 1
        elif tok.startswith("-"):
            i += 1
        else:
            break
    return tokens[i:]


def _is_protected_ref(ref: str) -> bool:
    name = ref.split(":")[-1].lstrip("+")
    if name.startswith("refs/heads/"):
        name = name[len("refs/heads/"):]
    return name in PROTECTED


def _push_positionals(rest: list[str]) -> tuple[bool, bool, list[str]]:
    """Return (has_all_or_mirror, has_explicit_repo_flag, positional_args) for `git push`."""
    has_all = False
    has_repo = False
    pos: list[str] = []
    i = 0
    while i < len(rest):
        tok = rest[i]
        if tok == "--":
            pos.extend(rest[i + 1:])
            break
        if tok in ("--all", "--mirror"):
            has_all = True
            i += 1
        elif tok.startswith("--repo="):
            has_repo = True
            i += 1
        elif tok == "--repo" and i + 1 < len(rest):
            has_repo = True
            i += 2
        elif tok in ("-o", "--push-option", "--receive-pack", "--exec") and i + 1 < len(rest):
            i += 2
        elif tok.startswith("-"):
            i += 1
        else:
            pos.append(tok)
            i += 1
    return has_all, has_repo, pos


def _new_branch_name(sub: str, rest: list[str]) -> str | None:
    """Extract the created branch name from git checkout -b/-B or git switch -c/-C/--create."""
    i = 0
    while i < len(rest):
        tok = rest[i]
        if sub == "checkout" and tok in ("-b", "-B") and i + 1 < len(rest):
            return rest[i + 1]
        if sub == "switch":
            if tok in ("-c", "-C", "--create", "--force-create") and i + 1 < len(rest):
                return rest[i + 1]
            if tok.startswith("--create="):
                return tok[len("--create="):]
            if tok.startswith("--force-create="):
                return tok[len("--force-create="):]
        i += 1
    return None


_REVIEW_VALUE_FLAGS = frozenset({"-b", "--body", "-F", "--body-file", "-R", "--repo"})


def _has_approve_flag(rest: list[str]) -> bool:
    i = 0
    while i < len(rest):
        tok = rest[i]
        if tok == "--":
            break
        if tok in _REVIEW_VALUE_FLAGS and i + 1 < len(rest):
            i += 2
            continue
        if tok == "--approve":
            return True
        if tok.startswith("-") and not tok.startswith("--") and "a" in tok[1:]:
            return True
        i += 1
    return False


def _is_ff_only_sync(rest: list[str]) -> bool:
    """True only when final ff mode is --ff-only and all targets are origin/main|master|FETCH_HEAD."""
    ff_mode: str | None = None
    targets: list[str] = []
    for tok in rest:
        if tok == "--ff-only":
            ff_mode = "ff-only"
        elif tok in ("--no-ff", "--ff"):
            ff_mode = tok.lstrip("-")
        elif not tok.startswith("-"):
            targets.append(tok)
    return (
        ff_mode == "ff-only"
        and bool(targets)
        and all(t in ("origin/main", "origin/master", "FETCH_HEAD") for t in targets)
    )


def _strip_outer_parens(seg: str) -> str:
    s = seg.strip()
    while s.startswith("(") and s.endswith(")"):
        depth = 0
        balanced = True
        for idx, ch in enumerate(s):
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0 and idx < len(s) - 1:
                    balanced = False
                    break
        if balanced and depth == 0:
            s = s[1:-1].strip()
        else:
            break
    return s


def check_command(cmd: str, cwd: str | Path, *, strict: bool = False) -> str | None:
    """Return a denial reason if `cmd` bypasses the factory flow, else None."""
    if os.environ.get("FACTORY_BYPASS_GUARD") == "1":
        return None
    cur_cwd = Path(cwd) if cwd else Path.cwd()
    for raw_segment in _split_segments(cmd):
        segment = _strip_outer_parens(raw_segment)
        try:
            tokens = shlex.split(segment)
        except ValueError:
            continue
        tokens = _strip_wrappers(tokens)
        if not tokens:
            continue
        if _is_gh_flow_invocation(tokens):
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
                has_all, has_repo, positionals = _push_positionals(rest)
                if has_all:
                    return (
                        "Blocked by factory-flow guard: `--all`/`--mirror` pushes protected branches. "
                        "Push a linked branch and open a PR with `gh_flow.py pr`."
                    )
                refs = positionals if has_repo else (positionals[1:] if len(positionals) >= 2 else [])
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
                if not _is_ff_only_sync(rest):
                    return (
                        f"Blocked by factory-flow guard: never merge locally into '{branch}'. "
                        "Open a PR via `factory-github-flow` (`gh_flow.py pr` -> review -> `gh_flow.py automerge`)."
                    )

            elif sub in ("checkout", "switch"):
                new_br = _new_branch_name(sub, rest)
                if new_br and not LINKED_OR_CHORE_RE.match(new_br):
                    return (
                        f"Blocked by factory-flow guard: branch '{new_br}' has no issue number. "
                        "Use `gh_flow.py branch` (`gh issue develop`), or prefix with `chore/` or `docs/`."
                    )

        elif exe == "gh":
            gh_args = _strip_gh_global_flags(tokens)
            if len(gh_args) >= 2 and gh_args[0] == "pr":
                root = _repo_root(cur_cwd)
                if not strict and not _is_factory_repo(root):
                    continue
                action = gh_args[1]
                rest = gh_args[2:]
                if action == "merge" and "--disable-auto" not in rest:
                    return (
                        "Blocked by factory-flow guard: never run `gh pr merge` directly "
                        "(it skips the mandatory agent review check). "
                        "Use `gh_flow.py review` followed by `gh_flow.py automerge <pr>`."
                    )
                if action == "review" and _has_approve_flag(rest):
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
    check_dir = p.resolve().parent if p.exists() else p.parent
    while not check_dir.exists() and check_dir != check_dir.parent:
        check_dir = check_dir.parent
    check_dir = check_dir.resolve()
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
        local_sha = parts[1]
        remote_ref = parts[2]
        if remote_ref in ("refs/heads/main", "refs/heads/master"):
            bad.append(f"{remote_ref} (direct push to protected branch)")
        elif remote_ref.startswith("refs/heads/"):
            if local_sha == ZERO_SHA:
                continue  # allow deleting non-protected remote branches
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
