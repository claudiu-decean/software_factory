# AGENTS.md: software_factory

This repo **is** the software factory: portable skills, agent roles, and
commands for Claude Code, Codex, GitHub Copilot, and Gemini CLI. Most changes
here are Markdown plus a few stdlib-only Python and Bash scripts.

## Commands
| Task | Command |
|---|---|
| Validate everything | `python3 scripts/validate.py` |
| Regenerate tool adapters (dist/) | `python3 scripts/sync.py` |
| Check adapters are fresh (CI) | `python3 scripts/sync.py --check` |
| Unit tests for scripts (fake `gh`, fake `claude`) | `python3 -m unittest discover -s tests` |
| Measure skill triggering (model calls; Claude Code) | `python3 scripts/trigger_evals.py [--skills a,b]` |
| Check workflow templates are SHA-pinned | `python3 skills/ship-ci-cd-pipeline/scripts/pin_actions.py --check skills/factory-new-project/templates` |
| Preview an install | `scripts/install.sh --project /tmp/x --dry-run` |
| Try the scaffolder | `python3 skills/factory-new-project/scripts/scaffold.py --dest /tmp/demo --stack python --dry-run` |

Before committing: `python3 scripts/validate.py && python3 scripts/sync.py && python3 -m unittest discover -s tests`,
then commit `dist/` together with the sources.

## Layout
- `skills/<phase>-<topic>/SKILL.md`: canonical skills (open Agent Skills
  format)
- `agents/*.md`, `commands/*.md`: canonical roles and commands; never edit
  `dist/` by hand
- `skills/factory-new-project/templates/`: greenfield scaffold (common layer,
  stacks, add-ons)
- `evals/<skill>.json`: trigger prompts and near misses per skill;
  `evals/overlaps.json`: triggers two skills could claim · `docs/`:
  compatibility, workflow, authoring guide

## Rules
- Follow `docs/authoring-guide.md`. Use the `meta-skill-authoring` skill to
  add or modify skills.
- Python scripts: stdlib only and Python 3.9 compatible. Bash: compatible
  with macOS bash 3.2.
- Pin third-party actions in templates to SHAs (use `pin_actions.py`).
- Update `docs/compatibility.md` when tool paths or formats change, and cite
  sources.
- Use Conventional Commits.

## Flow
- Start non-trivial work with the `factory-workflow` skill, also for changes to
  skills and when you work from another repo. Specs live in `docs/specs/<id>/`.
- On GitHub, open PRs for a spec or an issue with `factory-github-flow`, not
  with `gh pr create`. For a chore without an issue, follow `ship-git-workflow`.
- In this repo a separate agent reviews every PR before the merge. This file is
  the user's request for it, so do not ask again. If you skip a step, say so.
