# AGENTS.md

> Instructions for AI coding agents (Claude Code, Codex, Copilot, Gemini, ...).
> Humans: see README.md and CONTRIBUTING.md.

## Project
<one paragraph: what this is, who uses it, main tech>

## Commands (run from repo root)
| Task | Command |
|---|---|
| Setup | `make setup` |
| Lint | `make lint` |
| Format | `make format` |
| Typecheck | `make typecheck` |
| Test (all) | `make test` |
| Test (one) | `<e.g. pytest tests/test_x.py::test_y>` |
| Build | `make build` |
| Security audit | `make audit` |

Before every commit: `make lint typecheck test` must pass.

## Structure
- `src/`: application code
- `tests/`: tests mirror `src/` layout
- `docs/specs/`: feature specs (factory workflow state)
- `docs/adr/`: architecture decision records

## Conventions
- Conventional Commits (`feat:`, `fix:`, `chore:`, ...); small PRs.
- Tests first for bug fixes (write a failing regression test).
- <naming, error handling, logging conventions>

## Boundaries
- Never commit secrets, `.env` files, or credentials.
- Never edit generated code in `<path>` or vendored code in `<path>`.
- Ask before: adding dependencies, changing public APIs, DB migrations,
  CI/infra changes, deleting files.

## Software factory
This repo uses the software factory skills. Start non-trivial work with the
`factory-workflow` skill; specs live in `docs/specs/<id>/`.
- On GitHub, open PRs for a spec or an issue with `factory-github-flow`, not
  with `gh pr create`. For a chore without an issue, follow `ship-git-workflow`.
- Never push directly to `main`, never merge locally into `main`, and never
  run `gh pr merge` directly. Use `factory-github-flow` (`gh_flow.py`) for any
  non-chore change (even without a pre-existing spec or issue).
- In this repo a separate agent reviews every PR before the merge. Do not ask
  again, unless the user says otherwise. If you skip a step, say so.
- Stack skills tailored to this repo (`.factory-stacks.json`): <stack-* skills>.
- After a stack change (a language, framework or dependency manifest added
  or removed), run `python3 <skills-dir>/factory-bootstrap/scripts/stack_tailor.py check`
  (`<skills-dir>` is `.claude/skills` here, or `~/.claude/skills`) and, on
  drift, `apply`, so no stack skill is missing or left over.
