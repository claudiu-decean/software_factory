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
- Open PRs only with `factory-github-flow`, never with `gh pr create`. Every
  PR gets a review by a separate reviewer agent before the merge; this file is
  the user's request for it, so do not ask again. If you skip a step, say so.
- Stack skills tailored to this repo (`.factory-stacks.json`): <stack-* skills>.
- After a stack change (a language, framework or dependency manifest added
  or removed), run `python3 <skills-dir>/factory-bootstrap/scripts/stack_tailor.py check`
  (`<skills-dir>` is `.claude/skills` here, or `~/.claude/skills`) and, on
  drift, `apply`, so no stack skill is missing or left over.
