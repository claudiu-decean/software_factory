#!/usr/bin/env bash
# Install the software factory into agent tools, globally (your home dir) or into a project.
#
#   install.sh --global  [--tools all|claude,codex,copilot,gemini] [--copy] [--backup] [--with-stacks] [--no-hooks] [--dry-run]
#   install.sh --project <path> [--tools ...] [--link] [--backup] [--with-stacks] [--no-hooks] [--dry-run]
#
# Stack skills (stack-*) are tailored per repo: --global leaves them out (and prunes the
# stack links an older global install made); --project copies only the ones the repo's
# stack needs, via skills/factory-bootstrap/scripts/stack_tailor.py. --with-stacks installs
# all of them as before.
# Defaults: --global uses symlinks (a `git pull` here updates every tool);
#           --project copies files (so teammates get them through git).
# Existing files are never overwritten: identical ones are skipped, differing ones are
# skipped with a warning, unless --backup is given (then moved to <path>.bak.<timestamp>).
# Installed paths (and their source) are recorded in a manifest used by uninstall.sh.
# Compatible with macOS bash 3.2.
set -euo pipefail

FACTORY="$(cd "$(dirname "$0")/.." && pwd)"
MODE="" TARGET="" TOOLS="all" METHOD="" BACKUP=0 DRY_RUN=0 WITH_STACKS=0 NO_HOOKS=0 TAILOR_FAILED=0

usage() { sed -n '2,18p' "$0" | sed 's/^# \{0,1\}//'; exit "${1:-0}"; }
while [[ $# -gt 0 ]]; do
  case "$1" in
    --global) MODE=global; shift ;;
    --project) MODE=project; TARGET="${2:?--project needs a path}"; shift 2 ;;
    --tools) TOOLS="$2"; shift 2 ;;
    --link) METHOD=link; shift ;;
    --copy) METHOD=copy; shift ;;
    --backup) BACKUP=1; shift ;;
    --dry-run) DRY_RUN=1; shift ;;
    --with-stacks) WITH_STACKS=1; shift ;;
    --no-hooks) NO_HOOKS=1; shift ;;
    -h|--help) usage 0 ;;
    *) echo "unknown argument: $1" >&2; usage 1 ;;
  esac
done
[[ -n "$MODE" ]] || { echo "choose --global or --project <path>" >&2; usage 1; }
[[ "$TOOLS" == all ]] && TOOLS="claude,codex,copilot,gemini"
if [[ -z "$METHOD" ]]; then
  if [[ $MODE == global ]]; then METHOD=link; else METHOD=copy; fi
fi
if [[ $MODE == global ]]; then
  BASE="$HOME"; MANIFEST="$HOME/.software-factory/manifest-global.txt"
else
  [[ -d "$TARGET" ]] || { echo "project path not found: $TARGET" >&2; exit 1; }
  BASE="$(cd "$TARGET" && pwd)"; MANIFEST="$BASE/.software-factory-manifest.txt"
fi

has_tool() { [[ ",$TOOLS," == *",$1,"* ]]; }

# Map a project-relative destination to the real destination for this mode.
dest_for() {
  local rel="$1"
  if [[ $MODE == project ]]; then echo "$BASE/$rel"; return; fi
  case "$rel" in
    .github/agents/*)  echo "$HOME/.copilot/agents/${rel#.github/agents/}" ;;
    .github/prompts/*) echo "" ;;   # VS Code user prompts live in the editor profile; not installed globally
    *)                 echo "$HOME/$rel" ;;
  esac
}

python3 "$FACTORY/scripts/sync.py" >/dev/null   # make sure dist/ is fresh

INSTALLED=() SKIPPED=0 TS="$(date +%Y%m%d%H%M%S)"

same_content() { diff -rq "$1" "$2" >/dev/null 2>&1; }

place() {  # place <src> <project-relative-dest>
  local src="$1" rel="$2" dest
  dest="$(dest_for "$rel")"
  [[ -n "$dest" ]] || return 0
  if [[ -L "$dest" && "$(readlink "$dest")" == "$src" ]]; then
    INSTALLED+=("$dest	$src"); return 0                 # already linked
  fi
  if [[ -e "$dest" || -L "$dest" ]]; then
    if [[ $METHOD == copy ]] && same_content "$src" "$dest"; then
      INSTALLED+=("$dest	$src"); return 0               # identical copy
    fi
    if [[ $BACKUP -eq 1 ]]; then
      echo "  backup $dest -> $dest.bak.$TS"
      [[ $DRY_RUN -eq 1 ]] || mv "$dest" "$dest.bak.$TS"
    else
      echo "  skip   $dest (exists and differs; use --backup to replace)"
      SKIPPED=$((SKIPPED + 1)); return 0
    fi
  fi
  echo "  $METHOD   $dest"
  if [[ $NO_HOOKS -eq 0 ]]; then
  GUARD_PATH=""
  if has_tool claude; then
    GUARD_PATH="$BASE/.claude/skills/factory-github-flow/scripts/guard_flow.py"
  else
    GUARD_PATH="$BASE/.agents/skills/factory-github-flow/scripts/guard_flow.py"
  fi
  hook_args=(install --mode "$MODE" --base "$BASE" --guard "$GUARD_PATH" --tools "$TOOLS")
  [[ $DRY_RUN -eq 1 ]] && hook_args+=(--dry-run)
  python3 "$FACTORY/scripts/install_hooks.py" "${hook_args[@]}"
fi

if [[ $DRY_RUN -eq 0 ]]; then
    mkdir -p "$(dirname "$dest")"
    if [[ $METHOD == link ]]; then ln -s "$src" "$dest"; else cp -R "$src" "$dest"; fi
  fi
  INSTALLED+=("$dest	$src")
}

place_dist_dir() {  # place every file from dist/<reldir>
  local reldir="$1" f
  [[ -d "$FACTORY/dist/$reldir" ]] || return 0
  for f in "$FACTORY/dist/$reldir"/*; do
    place "$f" "$reldir/$(basename "$f")"
  done
}

if [[ "$(git -C "$FACTORY" rev-parse --git-dir 2>/dev/null)" == *"/worktrees/"* ]]; then
  echo "warning: installing from a linked worktree ($FACTORY); links break when it is cleaned up." >&2
  echo "         Install from the main clone after the PR merges." >&2
fi
echo "software factory -> $MODE ($BASE) tools=$TOOLS method=$METHOD$([[ $DRY_RUN -eq 1 ]] && echo ' [dry-run]')"

# An older global install linked every stack skill; take back the ones it recorded (#22).
if [[ $MODE == global && $WITH_STACKS -eq 0 && -f "$MANIFEST" ]]; then
  KEEP="$MANIFEST.keep"
  [[ $DRY_RUN -eq 1 ]] && KEEP=/dev/null
  [[ $DRY_RUN -eq 1 ]] || : > "$KEEP"
  while IFS=$'\t' read -r path src; do
    [[ -n "$path" ]] || continue
    case "$path" in
      "$HOME"/.claude/skills/stack-*|"$HOME"/.agents/skills/stack-*)
        if [[ -L "$path" && "$(readlink "$path")" == "$src" ]] || { [[ -d "$path" ]] && same_content "$src" "$path"; }; then
          echo "  pruned $path"
          [[ $DRY_RUN -eq 1 ]] || rm -rf "$path"
          continue
        fi
        [[ -e "$path" ]] && echo "  kept   $path (differs from the factory copy; remove it by hand if unused)" ;;
    esac
    printf '%s\t%s\n' "$path" "$src" >> "$KEEP"
  done < "$MANIFEST"
  [[ $DRY_RUN -eq 1 ]] || mv "$KEEP" "$MANIFEST"
fi

# Skills: Claude reads .claude/skills; Codex, Copilot and Gemini share .agents/skills.
for skill in "$FACTORY"/skills/*/; do
  skill="${skill%/}"; name="$(basename "$skill")"
  [[ $WITH_STACKS -eq 0 && $name == stack-* ]] && continue     # tailored per repo below
  has_tool claude && place "$skill" ".claude/skills/$name"
  if has_tool codex || has_tool copilot || has_tool gemini; then
    place "$skill" ".agents/skills/$name"
  fi
done

if has_tool claude;  then place_dist_dir .claude/agents;  place_dist_dir .claude/commands; fi
if has_tool codex;   then place_dist_dir .codex/agents; fi
if has_tool copilot; then place_dist_dir .github/agents;  place_dist_dir .github/prompts; fi
if has_tool gemini;  then place_dist_dir .gemini/agents;  place_dist_dir .gemini/commands; fi

# Project: copy only the stack skills this repo's stack needs (stack_tailor.py records them).
if [[ $MODE == project && $WITH_STACKS -eq 0 ]]; then
  tailor_tools=""
  has_tool claude && tailor_tools="claude"
  if has_tool codex || has_tool copilot || has_tool gemini; then tailor_tools="${tailor_tools:+$tailor_tools,}agents"; fi
  tailor_args=(apply --project "$BASE" --tools "$tailor_tools")
  [[ $DRY_RUN -eq 1 ]] && tailor_args+=(--dry-run)
  had_tailoring=0
  [[ -f "$BASE/.factory-stacks.json" ]] && had_tailoring=1
  if tailored="$(SOFTWARE_FACTORY_ROOT="$FACTORY" python3 "$FACTORY/skills/factory-bootstrap/scripts/stack_tailor.py" "${tailor_args[@]}" 2>&1)"; then
    echo "  tailored $tailored"
  else
    echo "error: stack tailoring failed: $tailored" >&2
    TAILOR_FAILED=1
  fi
  if [[ $DRY_RUN -eq 0 && $TAILOR_FAILED -eq 0 ]]; then
    # Record only what the tailoring manages, so uninstall never removes a repo's own files.
    if ! managed="$(python3 -c 'import json,sys; print(" ".join(json.load(open(sys.argv[1])).get("skills", {})))' "$BASE/.factory-stacks.json")"; then
      echo "error: stack tailoring failed: cannot read $BASE/.factory-stacks.json" >&2
      TAILOR_FAILED=1
    fi
    for name in $managed; do
      for d in .claude/skills .agents/skills; do
        [[ -d "$BASE/$d/$name" ]] && INSTALLED+=("$BASE/$d/$name	$FACTORY/skills/$name")
      done
    done
    [[ $had_tailoring -eq 0 ]] && INSTALLED+=("$BASE/.factory-stacks.json	")
  fi
fi

if [[ $NO_HOOKS -eq 0 ]]; then
  GUARD_PATH=""
  if has_tool claude; then
    GUARD_PATH="$BASE/.claude/skills/factory-github-flow/scripts/guard_flow.py"
  else
    GUARD_PATH="$BASE/.agents/skills/factory-github-flow/scripts/guard_flow.py"
  fi
  hook_args=(install --mode "$MODE" --base "$BASE" --guard "$GUARD_PATH" --tools "$TOOLS")
  [[ $DRY_RUN -eq 1 ]] && hook_args+=(--dry-run)
  python3 "$FACTORY/scripts/install_hooks.py" "${hook_args[@]}"
fi

if [[ $DRY_RUN -eq 0 ]]; then
  mkdir -p "$(dirname "$MANIFEST")"
  touch "$MANIFEST"
  printf '%s\n' ${INSTALLED[@]+"${INSTALLED[@]}"} | cat - "$MANIFEST" | sort -u > "$MANIFEST.tmp" && mv "$MANIFEST.tmp" "$MANIFEST"
  # Pointer so skills (meta-stack-skill) can find the factory repo to extend it.
  # Always the durable main clone: never a linked worktree that cleanup will delete.
  POINTER_ROOT="$FACTORY"
  common="$(git -C "$FACTORY" rev-parse --path-format=absolute --git-common-dir 2>/dev/null || true)"
  [[ -n "$common" && -d "$common" ]] && POINTER_ROOT="$(cd "$common/.." && pwd)"
  mkdir -p "$HOME/.software-factory"
  printf '%s\n' "$POINTER_ROOT" > "$HOME/.software-factory/factory-root"
fi

echo "done: ${#INSTALLED[@]} installed/up to date, $SKIPPED skipped. Manifest: $MANIFEST"
if has_tool claude && [[ $DRY_RUN -eq 0 ]]; then
  # Claude Code lists every pack's skills and commands, user and project, within ~1% of the context
  # window (~8,000 chars at 200k); past that it drops descriptions (#24).
  listing="$(python3 -c 'import sys; from pathlib import Path; sys.path.insert(0, sys.argv[1])
from factory_lib import installed_listing; print(installed_listing(*map(Path, sys.argv[2:])))' \
    "$FACTORY/scripts" "$HOME" "$BASE" 2>/dev/null)" || listing=unknown
  echo "listing: $listing chars of skill and command descriptions Claude Code loads here (all packs; budget ~8,000)"
  if [[ $listing =~ ^[0-9]+$ && $listing -gt 8000 ]]; then
    echo "warning: the skill listing is over budget, so Claude Code will drop some descriptions."
    if [[ $MODE == global ]]; then
      echo "  Install some packs per repo (install.sh --project <repo>), or raise skillListingBudgetFraction in settings."
    else
      echo "  Move a pack out of ~/.claude (that pack's uninstall.sh --global, then install it per repo), trim this repo's skills,"
      echo "  or raise skillListingBudgetFraction in settings."
    fi
  fi
fi
if [[ $TAILOR_FAILED -eq 1 ]]; then
  echo "stack tailoring failed (see above); fix it, then run stack_tailor.py apply --project $BASE" >&2
  exit 1
fi
if [[ $MODE == project ]]; then
  echo "next: commit the new folders, then run the factory-bootstrap skill to create AGENTS.md."
fi
if has_tool claude && { has_tool copilot; }; then
  echo "note: Copilot also scans .claude/skills, so it may list each skill twice (same content)."
fi
