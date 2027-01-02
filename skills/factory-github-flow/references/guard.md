# Flow enforcement guardrails (4 rings)

Prose instructions alone do not guarantee coding agents follow the mandatory flow.
The factory enforces it with four concentric rings:

## 1. Server-side GitHub gate (`factory-flow.yml`)
Template: `skills/factory-new-project/templates/common/.github/workflows/factory-flow.yml`.
- Zero third-party actions (built-in `gh` + `python3` with `GITHUB_TOKEN`).
- Fails CI unless a trusted `<!-- factory-agent-review verdict=comment -->` review exists
  on the current `HEAD` commit SHA (with no unaddressed `request-changes`).
- Requires `Closes #N` / `Fixes #N` / `Resolves #N` and `<type>/<id>-<slug>` branch naming
  (exempts draft PRs and `chore:`/`docs:` titles).
- Audit a repo anytime with `python3 scripts/gh_flow.py doctor` (exits 0; check JSON `"ok": true|false`).

## 2. Local git hooks (`.pre-commit-config.yaml`)
- `no-commit-to-branch` blocks direct commits on `main`/`master` across every agent and CLI.
- `factory-pre-push-guard` (`stages: [pre-push]`) reads `PRE_COMMIT_REMOTE_BRANCH` and
  `PRE_COMMIT_TO_REF` (since `pre-commit` consumes stdin), blocks pushes to `main`/`master`
  and unlinked non-chore branch names (`chore/` and `docs/` exempted; deleting non-protected
  branches allowed). For multi-ref pushes, `pre-commit` only sets env vars for the first
  non-delete ref; CI `factory-flow.yml` remains authoritative.

## 3. Agent `PreToolUse` guard (`scripts/guard_flow.py`)
Installed automatically by `scripts/install.sh` (opt out with `--no-hooks`) via
`scripts/install_hooks.py`:
- **Antigravity:** `.agents/hooks.json` (project) or `~/.gemini/config/hooks.json` (global)
- **Claude Code:** `.claude/settings.json` (project or global)

Only activates inside git repos whose `AGENTS.md` mentions `factory-github-flow` or
`factory-workflow` (pass `--strict` to enforce everywhere). Blocks:
- `git push` to `main`/`master`
- local `git merge` while on `main`/`master` (allows `git merge --ff-only origin/main`)
- direct `gh pr merge` (allows `gh pr merge <n> --disable-auto`)
- `gh pr review --approve` / `-a`
- unlinked `git checkout -b` / `git switch -c` (exempts `<type>/<id>-<slug>`, `chore/*`, `docs/*`)
- file edits while checked out on `main`/`master`

Escape hatch for intentional maintenance: export `FACTORY_BYPASS_GUARD=1` in the parent
shell (inline `FACTORY_BYPASS_GUARD=1 git ...` prefixes are stripped and ignored).

## 4. Skill triggering, evals, and `AGENTS.md`
Tight routing descriptions, overlap evals, and explicit rules in `AGENTS.md` keep agents on
the happy path before hitting rings 1–3.
