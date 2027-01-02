# AGENTS.md

> Instructions for AI coding agents (Claude Code, Codex, Copilot, Gemini, ...).

## Project
{{name}}: {{description}}
Stack: {{stack}}. See `docs/adr/` for key decisions.

## Commands (run from repo root)
| Task | Command |
|---|---|
| Setup | `make setup` |
| Lint | `make lint` |
| Format | `make format` |
| Typecheck | `make typecheck` |
| Test | `make test` |
| Build | `make build` |
| Security audit | `make audit` |

Before every commit: `make lint typecheck test` must pass.
CI runs the same targets (`.github/workflows/ci.yml`).

## Conventions
- Conventional Commits (`feat:`, `fix:`, `chore:` ...). PR titles too (CI-enforced).
- Branch per change: `feat/<id>-<slug>`, `fix/<id>-<slug>`. Never push to `main`.
- TDD: write a failing test first; bug fixes need a regression test.
- Keep PRs small (< ~400 changed lines).

## Boundaries
- Never commit secrets or `.env` files; gitleaks runs in pre-commit and CI.
- Ask before: adding dependencies, changing public APIs, DB migrations,
  editing `.github/workflows/`, deleting files.
- Do not disable lint rules, type checks, or tests to make CI pass.

## Software factory
Some tools list skills by name only, so load these by name:
- `factory-workflow` for any non-trivial change: it routes to the right
  phase skill. Specs live in `docs/specs/<id>/`.
- On GitHub, open PRs for a spec or an issue with `factory-github-flow`, not
  with `gh pr create`. For a chore without an issue, follow `ship-git-workflow`.
- Never push directly to `main`, never merge locally into `main`, and never
  run `gh pr merge` directly. Use `factory-github-flow` (`gh_flow.py`) for any
  non-chore change (even without a pre-existing spec or issue).
- In this repo a separate agent reviews every PR before the merge. Do not ask
  again, unless the user says otherwise. If you skip a step, say so.
- `stack-{{stack}}` before writing, testing, or reviewing code in this repo
  (tailored into the repo; see `.factory-stacks.json`).
- After a stack change (a language, framework or dependency manifest added
  or removed), run `python3 <skills-dir>/factory-bootstrap/scripts/stack_tailor.py check`
  (`<skills-dir>` is `.claude/skills` here, or `~/.claude/skills`) and, on
  drift, `apply`, so no stack skill is missing or left over.
