---
name: meta-stack-skill
description: >-
  Adds a missing stack skill for a language or framework to the factory
  through a source-cited PR. Use when a project picks a stack the factory
  lacks, or stack_coverage.py reports a gap.
license: MIT
metadata:
  phase: meta
  version: 1.0.0
  inputs: stack, framework, the project that needs it
  outputs: factory issue and PR, draft skill used by the project, reinstalled factory after merge
  next: factory-github-flow, meta-skill-authoring
---

# Extend the factory with a stack skill

The factory grows from real projects, but every change goes through review:
**never edit installed copies** (`~/.claude/skills`, `~/.agents/skills`, a
project's vendored folders). Change the factory repo, through its own
GitHub flow.

## When to use / when not
- Use: `stack_coverage.py` reports `missing`. For example, a project picks
  Elixir (no `stack-elixir`), or Python with FastAPI (no
  `stack-python-fastapi`).
- Not: the skill exists but is out of date. Open a normal factory issue
  with the corrections (same flow, smaller change). Not for a library
  that's only a minor dependency; framework skills are for frameworks that
  shape the code (web frameworks, ORMs, ML frameworks, UI frameworks).

## Naming (two levels only)
| Kind | Name | `metadata` |
|---|---|---|
| Language | `stack-<lang>` (matches the scaffold pack name, e.g. `stack-typescript-node`) | `stack` |
| Framework | `stack-<lang>-<framework>` (e.g. `stack-python-fastapi`, `stack-python-pytorch`) | `stack`, `framework` |

Always also `phase: stack`, `sources` (official https docs), and
`verified: YYYY-MM-DD`. The validator enforces these and the section shape.

## Procedure
1. **Check coverage** (from the project):
   ```bash
   python3 <skills-dir>/meta-stack-skill/scripts/stack_coverage.py --stack <lang> [--framework <fw>]
   ```
   Note `factory_root` and `missing`. If nothing is missing but
   `reinstall_needed` is set, run `<factory_root>/scripts/install.sh
   --global` and stop.
2. **Tell the user and get one OK.** This creates an issue, a branch, and a
   PR in the factory repo (`<factory_root>`). If they decline, write the
   draft into the project's `docs/` as notes and stop.
3. **Factory issue and worktree** (run from `<factory_root>`, which is
   where `gh` reads the repo from):
   ```bash
   cd <factory_root> && git pull --ff-only
   ```
   Write `<factory_root>/docs/specs/0000-stack-<name>/spec.md` with your file
   tools, filled in from [templates/stack-spec.md](templates/stack-spec.md).
   Then:
   ```bash
   cd <factory_root>
   python3 <factory_root>/skills/factory-github-flow/scripts/gh_flow.py issue docs/specs/0000-stack-<name>
   python3 <factory_root>/skills/factory-github-flow/scripts/gh_flow.py branch docs/specs/<n>-stack-<name> --worktree
   ```
   Work **only inside the printed worktree path** from here on. The
   project's checkout and the main factory checkout stay untouched.
4. **Research from official sources.** Read the language's or framework's
   own docs, release notes, and security guidance. Record every URL in
   `metadata.sources`, and the date in `verified`. State versions as "current
   as of <date>". Never invent tool names, flags, or versions; if unsure,
   say so in the skill.
5. **Write the skill** from [templates/stack-skill.md](templates/stack-skill.md):
   - **Language skill:** the sections Toolchain, Project layout, Lint,
     format, and types, Unit tests, **Integration tests**, Security,
     Dependencies, Packaging, Docker, and CI, Observability, Common
     mistakes, and Definition of done. Aim for 150–250 lines; deeper
     material goes in `references/`.
   - **Framework skill:** When to use / when not, framework-specific topic
     sections, Testing (including integration), Security, Common mistakes,
     and Definition of done. Point to the language skill for everything
     generic.
   - Include a description with "Use when …" triggers (what it is, when to
     load it).
   - Add its detection entry to
     [references/stack-markers.json](references/stack-markers.json): the
     marker files (`files`), or for a framework the package name
     (`dependency`, `dependency_files`) and `requires: stack-<lang>`. The
     validator rejects a stack skill without one.
6. **New language only: add a scaffold pack**
   `skills/factory-new-project/templates/stacks/<lang>/` with:
   - `stack.json`
   - a `Makefile` with the uniform targets (`setup lint format typecheck
     test build audit run`)
   - `gitignore.stack`
   - `.github/workflows/ci.yml` with an aggregate `ci` job, pinned with
     `python3 <worktree>/skills/ship-ci-cd-pipeline/scripts/pin_actions.py <dir>`
   - `docker/Dockerfile`
   - a hello skeleton with one passing test
7. **Eval and checks** (in the worktree): add `evals/<skill-name>.json`
   (should-trigger prompts, a near miss for the neighboring stack skill,
   expected behavior), then run
   ```bash
   cd <worktree> && python3 <worktree>/scripts/validate.py && python3 <worktree>/scripts/sync.py \
     && python3 -m unittest discover -s tests
   ```
   For a scaffold pack, also scaffold a scratch project and run its
   `make lint typecheck test build` if the toolchain is installed.
8. **PR:** commit (`feat(stack): add stack-<name>`, Refs #n), push, then
   `python3 <worktree>/skills/factory-github-flow/scripts/gh_flow.py pr docs/specs/<n>-stack-<name>`
   (from the worktree).
   Then get the mandatory agent review and turn on auto-merge
   (factory-github-flow, step 4).
9. **Continue the project with the draft.** Read
   `<worktree>/skills/stack-<name>/SKILL.md` directly and follow it. For a
   new scaffold pack, scaffold with
   `<worktree>/skills/factory-new-project/scripts/scaffold.py`. Tell the user the
   project is using a draft that is pending factory PR #<pr>.
10. **After the user approves and the PR merges**
    (`gh_flow.py status <pr>` shows MERGED):
    ```bash
    git -C <factory_root> pull --ff-only
    <factory_root>/scripts/install.sh --global      # links any new non-stack skills
    python3 <factory_root>/skills/factory-bootstrap/scripts/stack_tailor.py apply --project <project>
    cd <factory_root> && python3 <factory_root>/skills/factory-github-flow/scripts/gh_flow.py cleanup <pr>
    ```
    Start a new agent session (some tools only load skills at startup), and
    re-run `stack_coverage.py`. It should report `action: none`.

## Without GitHub or push rights
If `gh` is not authenticated, or the factory repo isn't yours, still do steps
3–7 on a local branch, without `issue`. Then give the user the branch and
the exact `gh pr create` command, or ask them to open an issue upstream.
Never skip the review step by installing the draft globally.

## Definition of done
- [ ] Coverage check run; the gap and the factory root reported to the user
- [ ] Factory issue, linked worktree branch, and PR created (or the offline path explained)
- [ ] Skill passes the validator: phase `stack`, `sources` (official https URLs), `verified` date, required sections
- [ ] Eval added; validate, sync, and unit tests green in the worktree
- [ ] Project continued on the draft, with the user told it is pending review
- [ ] After merge: factory pulled, reinstalled, worktree cleaned up, coverage `action: none`
