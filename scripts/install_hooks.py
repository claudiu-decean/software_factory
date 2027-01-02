#!/usr/bin/env python3
"""Install or remove the software factory PreToolUse guard hook (stdlib only, Python 3.9+).

Wires `guard_flow.py` into:
  - Antigravity: <base>/.agents/hooks.json (project) or <base>/.gemini/config/hooks.json (global)
  - Claude Code: <base>/.claude/settings.json (project or global)

Idempotent: preserves existing user hooks/settings and deletes config files only when empty.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

AGY_HOOK_KEY = "factory-flow-guard"
GUARD_MARKER = "guard_flow.py"


def _load_json(path: Path) -> dict:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _write_json(path: Path, data: dict, dry_run: bool) -> None:
    if dry_run:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def _remove_if_empty(path: Path, dry_run: bool) -> None:
    if dry_run:
        return
    if path.is_file():
        path.unlink()
    parent = path.parent
    while parent.name in ("config", ".gemini", ".agents", ".claude"):
        try:
            parent.rmdir()
        except OSError:
            break
        parent = parent.parent


def _has_tool(tools: list[str], name: str) -> bool:
    return "all" in tools or name in tools


def _agy_hooks_path(mode: str, base: Path) -> Path:
    return base / ".gemini" / "config" / "hooks.json" if mode == "global" else base / ".agents" / "hooks.json"


def _claude_settings_path(base: Path) -> Path:
    return base / ".claude" / "settings.json"


def _install_agy(path: Path, guard: str, dry_run: bool) -> None:
    data = _load_json(path)
    data[AGY_HOOK_KEY] = {
        "PreToolUse": [
            {
                "matcher": "run_command|write_file|edit_file",
                "hooks": [
                    {
                        "type": "command",
                        "command": f"python3 {guard}",
                        "timeout": 10,
                    }
                ],
            }
        ]
    }
    _write_json(path, data, dry_run)
    print(f"  hook   {path} ({AGY_HOOK_KEY})")


def _uninstall_agy(path: Path, dry_run: bool) -> None:
    if not path.is_file():
        return
    data = _load_json(path)
    if AGY_HOOK_KEY not in data:
        return
    del data[AGY_HOOK_KEY]
    if data:
        _write_json(path, data, dry_run)
    else:
        _remove_if_empty(path, dry_run)
    print(f"  unhook {path} ({AGY_HOOK_KEY})")


def _entry_has_guard(entry: object) -> bool:
    if not isinstance(entry, dict):
        return False
    hooks = entry.get("hooks")
    if not isinstance(hooks, list):
        return False
    return any(isinstance(h, dict) and GUARD_MARKER in str(h.get("command", "")) for h in hooks)


def _install_claude(path: Path, guard: str, dry_run: bool) -> None:
    data = _load_json(path)
    hooks = data.get("hooks")
    if not isinstance(hooks, dict):
        hooks = {}
    pre = hooks.get("PreToolUse")
    if not isinstance(pre, list):
        pre = []
    pre = [e for e in pre if not _entry_has_guard(e)]
    pre.append(
        {
            "matcher": "Bash|Edit|Write|MultiEdit",
            "hooks": [
                {
                    "type": "command",
                    "command": f"python3 {guard}",
                    "timeout": 10,
                }
            ],
        }
    )
    hooks["PreToolUse"] = pre
    data["hooks"] = hooks
    _write_json(path, data, dry_run)
    print(f"  hook   {path} (PreToolUse)")


def _uninstall_claude(path: Path, dry_run: bool) -> None:
    if not path.is_file():
        return
    data = _load_json(path)
    hooks = data.get("hooks")
    if not isinstance(hooks, dict):
        return
    pre = hooks.get("PreToolUse")
    if not isinstance(pre, list):
        return
    new_pre = [e for e in pre if not _entry_has_guard(e)]
    if len(new_pre) == len(pre):
        return
    if new_pre:
        hooks["PreToolUse"] = new_pre
    else:
        del hooks["PreToolUse"]
    if hooks:
        data["hooks"] = hooks
    else:
        del data["hooks"]
    if data:
        _write_json(path, data, dry_run)
    else:
        _remove_if_empty(path, dry_run)
    print(f"  unhook {path} (PreToolUse)")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="action", required=True)

    for action in ("install", "uninstall"):
        p = sub.add_parser(action)
        p.add_argument("--mode", choices=["global", "project"], required=True)
        p.add_argument("--base", required=True)
        p.add_argument("--tools", default="all")
        p.add_argument("--dry-run", action="store_true")
        if action == "install":
            p.add_argument("--guard", required=True)

    args = ap.parse_args(argv)
    base = Path(args.base)
    tools = [t.strip() for t in args.tools.split(",") if t.strip()]

    if args.action == "install":
        if _has_tool(tools, "claude"):
            _install_claude(_claude_settings_path(base), args.guard, args.dry_run)
        if any(_has_tool(tools, t) for t in ("gemini", "codex", "copilot", "antigravity")):
            _install_agy(_agy_hooks_path(args.mode, base), args.guard, args.dry_run)
    else:
        _uninstall_claude(_claude_settings_path(base), args.dry_run)
        _uninstall_agy(_agy_hooks_path(args.mode, base), args.dry_run)
    return 0


if __name__ == "__main__":
    sys.exit(main())
