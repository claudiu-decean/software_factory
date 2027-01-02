# Spec: enforce mandatory factory flow across CI, git hooks, and PreToolUse

- **Issue:** https://github.com/claudiu-decean/software_factory/issues/33

- **Status:** Approved (2027-01-02) · **Date:** 2027-01-02 · **Approver:** claudiu-decean

## Problem
On 2027-01-02 in `omni_vision`, an agent skipped `factory-github-flow` despite `AGENTS.md` naming `factory-workflow`, created an unlinked branch (`perf/frozen-training-speed`), and initially proposed a local merge into `main`. Spec 0027 previously deferred a guard hook pending another real-world occurrence; this is that occurrence.

Prose instructions alone cannot guarantee compliance across coding agents (Antigravity, Claude Code, Codex, Copilot, Gemini CLI). This spec adds four concentric enforcement rings:
1. **Server-side GitHub gate:** `factory-flow.yml` workflow template + `gh_flow.py doctor`.
2. **Local git hooks:** `no-commit-to-branch` and `pre-push` branch/target guard in `.pre-commit-config.yaml`.
3. **Agent `PreToolUse` hook:** stdlib-only `guard_flow.py` supporting Antigravity and Claude Code JSON schemas plus CLI/`pre-push` modes, wired by `install.sh`/`uninstall.sh` via `install_hooks.py`.
4. **Skill triggering, evals, and `AGENTS.md` templates:** tighter routing descriptions (keeping descriptions ≤ 140 chars), fixed evals, stronger `AGENTS.md` rules, and `docs/compatibility.md` updates.

## Acceptance criteria
- AC1: `skills/factory-new-project/templates/common/.github/workflows/factory-flow.yml` requires a trusted `<!-- factory-agent-review verdict=comment -->` review on `head.sha` (with no unaddressed `request-changes`), `Closes #N` / `Fixes #N` / `Resolves #N`, and `<type>/<id>-<slug>` branch naming (exempting `chore:`/`docs:` and drafts), using zero third-party actions. `gh_flow.py doctor` audits workflow, pre-commit, `AGENTS.md`, and `main` branch protection/rulesets.
- AC2: `skills/factory-new-project/templates/common/.pre-commit-config.yaml` includes `no-commit-to-branch` (`main`, `master`) and a self-contained local `pre-push` hook blocking pushes to `main`/`master` and unlinked non-chore branch names (exempting `chore/`/`docs/`, `FACTORY_BYPASS_GUARD=1`).
- AC3: `skills/factory-github-flow/scripts/guard_flow.py` (stdlib only, Python 3.9+) supports Antigravity `PreToolUse`, Claude Code `PreToolUse`, `--command`, and `--git-pre-push`, blocking direct pushes/merges/edits on `main`/`master` (allowing `--ff-only origin/main`), direct `gh pr merge` (allowing `--disable-auto`), `gh pr review --approve`, and unlinked non-chore branch creation, only inside factory repos (or `--strict`), with `FACTORY_BYPASS_GUARD=1` escape hatch. `scripts/install_hooks.py` installs/uninstalls hooks idempotently from `install.sh`/`uninstall.sh` (`--no-hooks` opt-out) without clobbering existing user settings.
- AC4: `factory-github-flow`, `ship-git-workflow`, and `factory-workflow` SKILL.md files, `evals/factory-github-flow.json`, `evals/ship-git-workflow.json`, both `AGENTS.md` templates, `references/guard.md`, and `docs/compatibility.md` are updated within all listing/description/word limits; `dist/` is regenerated via `scripts/sync.py`.
- AC5: `python3 scripts/validate.py`, `python3 scripts/sync.py --check`, `python3 skills/ship-ci-cd-pipeline/scripts/pin_actions.py --check skills/factory-new-project/templates`, and `python3 -m unittest discover -s tests` all exit 0.

## Non-goals
- Refreshing `omni_vision` (or other consumer repos) in this PR — do that as a separate follow-up PR.
- Aggressively shrinking existing skill descriptions below the 140-char aim.
