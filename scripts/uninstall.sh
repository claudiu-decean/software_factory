#!/usr/bin/env bash
# Remove what install.sh installed, using its manifest. Only listed paths are removed,
# and only while they still match the factory (symlink to it, or identical copy).
# Locally modified copies are kept unless --force.
#
#   uninstall.sh --global [--dry-run] [--force]
#   uninstall.sh --project <path> [--dry-run] [--force]
set -euo pipefail

FACTORY="$(cd "$(dirname "$0")/.." && pwd)"
MODE="" TARGET="" DRY_RUN=0 FORCE=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    --global) MODE=global; shift ;;
    --project) MODE=project; TARGET="${2:?--project needs a path}"; shift 2 ;;
    --dry-run) DRY_RUN=1; shift ;;
    --force) FORCE=1; shift ;;
    -h|--help) sed -n '2,8p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "unknown argument: $1" >&2; exit 1 ;;
  esac
done
case "$MODE" in
  global)  BASE="$HOME"; MANIFEST="$HOME/.software-factory/manifest-global.txt" ;;
  project) BASE="$(cd "$TARGET" && pwd)"; MANIFEST="$BASE/.software-factory-manifest.txt" ;;
  *) echo "choose --global or --project <path>" >&2; exit 1 ;;
esac
if [[ ! -f "$MANIFEST" ]]; then
  if [[ -f "$FACTORY/scripts/install_hooks.py" ]]; then
    unhook_args=(uninstall --mode "$MODE" --base "$BASE")
    [[ $DRY_RUN -eq 1 ]] && unhook_args+=(--dry-run)
    python3 "$FACTORY/scripts/install_hooks.py" "${unhook_args[@]}"
  fi
  echo "no manifest at $MANIFEST: nothing else to uninstall"
  exit 0
fi

removed=0 kept=0
while IFS=$'\t' read -r path src; do
  [[ -n "$path" ]] || continue
  case "$path" in "$BASE"/*) ;; *) echo "  refuse $path (outside $BASE)"; continue ;; esac
  if [[ $path == */.factory-stacks.json && -f "$path" ]]; then
    # 0: plain tailoring record (remove); 1: user settings; 2: unreadable. Never removed by --force.
    rc=0
    python3 -c 'import json,sys
try:
    d = json.load(open(sys.argv[1]))
except Exception:
    sys.exit(2)
sys.exit(1 if isinstance(d, dict) and (d.get("include") or d.get("exclude")) else 0)' "$path" 2>/dev/null || rc=$?
    if [[ $rc -ne 0 ]]; then
      why="could not be checked"
      [[ $rc -eq 1 ]] && why="has include/exclude settings"
      [[ $rc -eq 2 ]] && why="cannot be read as JSON"
      echo "  keep   $path ($why; --force does not remove it: delete it by hand if unused, then run uninstall again)"
      kept=$((kept + 1)); continue
    fi
  fi
  if [[ -e "$path" || -L "$path" ]]; then
    if [[ $FORCE -eq 0 && -n "${src:-}" && ! -L "$path" ]] && ! diff -rq "$src" "$path" >/dev/null 2>&1; then
      echo "  keep   $path (modified locally; use --force to remove)"
      kept=$((kept + 1)); continue
    fi
    echo "  remove $path"
    [[ $DRY_RUN -eq 1 ]] || rm -rf "$path"
    removed=$((removed + 1))
  fi
done < "$MANIFEST"

if [[ -f "$FACTORY/scripts/install_hooks.py" ]]; then
  unhook_args=(uninstall --mode "$MODE" --base "$BASE")
  [[ $DRY_RUN -eq 1 ]] && unhook_args+=(--dry-run)
  python3 "$FACTORY/scripts/install_hooks.py" "${unhook_args[@]}"
fi

if [[ $DRY_RUN -eq 0 && $kept -eq 0 ]]; then
  rm -f "$MANIFEST"
  [[ $MODE == global ]] && rm -f "$HOME/.software-factory/factory-root"
  # prune now-empty directories we may have created
  for d in .claude/skills .claude/agents .claude/commands .agents/skills .agents .codex/agents \
           .github/agents .github/prompts .gemini/agents .gemini/commands .copilot/agents; do
    [[ -d "$BASE/$d" ]] && rmdir "$BASE/$d" 2>/dev/null || true
  done
  for d in .claude .codex .gemini .copilot .github .software-factory; do
    [[ -d "$BASE/$d" ]] && rmdir "$BASE/$d" 2>/dev/null || true
  done
fi
echo "done: $removed paths removed, $kept kept"
