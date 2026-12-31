# Spec 0000: tailor stack skills to each project

- **Status:** Approved
- **Author:** Claude (/plan) · **Approver:** claudiu-decean · **Date:** 2026-12-31
- **Issue:** https://github.com/claudiu-decean/software_factory/issues/22
- **PR:**

## Problem
The 7 `stack-*` skills are installed globally, so every session lists all of
them (1,381 of the 7,287 listing characters) even though a repo uses one or
two. Together with a second pack (researcher, about 2,650 characters) the
listing goes past the ~8,000-character budget, and Claude Code starts dropping
descriptions. The stack skills a repo needs also change over its life (a
framework is added, a language is removed), and nothing notices.

## Goals
- A global install no longer lists stack skills; a project lists only the ones
  its stack needs.
- An agent detects when the stack changed and brings the tailored set back in
  line: no missing and no unneeded stack skills.

## Non-goals
- Shortening other descriptions or merging skills (separate change).
- `disable-model-invocation` for other skills (rejected: see the review of point 2).
- Running the factory inside the project's own CI.

## Users and stories
### S1: Global install without stack skills
As a factory user, I want `install.sh --global` to leave out stack skills, so that every session's listing stays small.

**Acceptance criteria**
- AC1.1: Given `install.sh --global`, then no `stack-*` skill is linked into `~/.claude/skills` or `~/.agents/skills`; `--with-stacks` restores the old behaviour.
- AC1.2: Given a global install made before this change, when `install.sh --global` runs again, then the `stack-*` links it recorded in its manifest are removed (and reported), and nothing else is touched.
- AC1.3: Given `install.sh --project`, then stack skills are not copied wholesale; the installer runs the tailoring step for that project instead.

### S2: Tailor a project
As an agent onboarding or scaffolding a repo, I want the matching stack skills copied into it, so that the repo carries only the stack skills it needs.

**Acceptance criteria**
- AC2.1: Given a repo with stack marker files (for example `pyproject.toml`, `go.mod`, `package.json`, `Cargo.toml`, `*.csproj`, `pom.xml`/`build.gradle*`), when `stack_tailor.py detect` runs, then it reports each language and framework with the files that prove it, skipping vendored and build folders.
- AC2.2: Given a Python repo whose dependencies include `torch`, then detection reports both `stack-python` and `stack-python-pytorch`; a framework skill always brings its language skill.
- AC2.3: Given `stack_tailor.py apply`, then the wanted skills are copied into the repo's `.claude/skills/` and/or `.agents/skills/`, and `.factory-stacks.json` records each skill, its source hash and the evidence.
- AC2.4: Given `include` or `exclude` lists in `.factory-stacks.json`, then they override detection (for stacks detection cannot see, or skills a team does not want).
- AC2.5: Given factory-bootstrap or factory-new-project, then each runs the tailoring step and references the tailored skills in `AGENTS.md`.

### S3: Re-tailor when the stack changes
As a maintainer, I want an agent to check the tailoring whenever the tech stack changes, so that no stack skill is missing and none is left over.

**Acceptance criteria**
- AC3.1: Given `stack_tailor.py check`, then it prints one JSON line listing `missing`, `unneeded`, `stale` (factory has a newer version) and `modified` (local edits) skills, and exits 0 when in sync and 1 on drift.
- AC3.2: Given a repo that drops `torch` or adds `go.mod`, when `check` runs, then `stack-python-pytorch` is reported unneeded, or `stack-go` missing.
- AC3.3: Given `apply`, then it adds missing skills, refreshes stale ones, and removes unneeded ones only if the factory put them there and they are unmodified; modified copies are reported and kept.
- AC3.4: Given factory-workflow, then it runs `check` at the start of every task and in Self-verify when the diff touches a stack marker or dependency manifest, and on drift it runs `apply` (telling the user what was added or removed).
- AC3.5: Given the AGENTS.md templates, then they tell any agent to run `check` after changing the stack (new or removed language, framework or dependency manifest), so the rule holds outside factory-workflow too.
- AC3.6: Given build-implement-tdd, ops-dependency-upgrade and define-architecture-design, then each says in one line: if this change adds or removes a language, framework or manifest, re-run the tailoring check.

### S4: Factory consistency
**Acceptance criteria**
- AC4.1: Given every `stack-*` skill, then the validator requires a detection entry for it in `stack-markers.json`, and meta-stack-skill adds one for a new stack.
- AC4.2: Given `stack_coverage.py`, then "installed" counts project copies and its advice for an uninstalled skill is to run `stack_tailor.py apply`, not a global reinstall.
- AC4.3: Given the listing check, then the global listing (all non-stack skills) and the worst single-project listing (global plus its largest stack set) both stay at or under 8,000 characters.

## Non-functional requirements
| Area | Requirement |
|---|---|
| Portability | Python 3.9 stdlib only; bash 3.2; works through symlinked installs |
| Safety | Never deletes a file the tailoring did not create, or one edited locally; `--dry-run` everywhere |
| Cost | `check` finishes in under 1 s on a 10k-file repo and prints one line |
