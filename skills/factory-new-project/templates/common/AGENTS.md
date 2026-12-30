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
Use the `factory-workflow` skill for non-trivial work. Specs: `docs/specs/<id>/`.
Skills: `factory-workflow` (start here), `stack-{{stack}}` (this stack's practices).
