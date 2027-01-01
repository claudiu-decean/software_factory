---
name: factory-workflow
description: >-
  Takes work from idea to merged PR through gated phases. Use for a whole
  feature, or when unsure. Not for one task (use build-implement-tdd).
license: MIT
metadata:
  phase: factory
  version: 1.0.0
  inputs: user request, issue link, or spec id
  outputs: docs/specs/<id>/ (spec.md, design.md, tasks.md, status.md)
  next: define-requirements-spec, factory-github-flow, factory-new-project, build-debugging
---

# Factory workflow

Each phase has one owning skill and an exit gate. Never skip a gate
silently: say which and why.

## When to use / when not
- Use: changes beyond ~1 file or ~30 lines, new projects, work spanning phases.
- Not: one-line fixes, questions, or a request for one specific skill.

## Step 0: Orient (always)
1. Before you write any file, even a draft, start in
   [your own worktree](../factory-github-flow/references/worktrees.md).
2. Read the nearest `AGENTS.md` (and any nested one for the touched area).
   If none exists, run **factory-bootstrap** first.
3. Find the verify commands in `AGENTS.md` (or `make lint test build`). Run
   them at every gate.
4. **Stack tailoring check.** Run
   `python3 ../factory-bootstrap/scripts/stack_tailor.py check`. On drift
   (exit 1: a stack skill missing, unneeded or stale), run `apply`, tell the
   user what was added or removed, and note it under Decisions in `status.md`.
   Copies listed as `modified` (edited, or from an older factory version)
   are never changed: ask the user whether to send the edits to the factory,
   or delete the copy if unused.
   Repeat it after a stack change (language, framework or dependency
   manifest).
5. Classify the request (routing table below).

## Routing table
| Request looks like | Start at | Track |
|---|---|---|
| "New project / new repo / start from scratch" | factory-new-project | Greenfield |
| New feature, story, epic (`/feature`) | define-requirements-spec | Full |
| Bug, regression, failing test | build-debugging | Fix |
| "Clean up / restructure" with no behavior change | build-refactoring | Light |
| Review a PR or diff | verify-code-review | Verify only |
| Security concern, audit | verify-security-review | Verify only |
| Static analysis / CodeQL / lint findings | verify-static-analysis | Verify only |
| Outage, alert, prod error | ops-incident-response | Ops |
| Dependency bumps, CVE alerts | ops-dependency-upgrade | Ops |
| Schema change | ops-database-migration | Full |
| CI broken / add pipeline | ship-ci-cd-pipeline | Ship |
| Cut a release | ship-release-management | Ship |
| A stack with no `stack-*` skill | meta-stack-skill | Factory PR (then continue) |
| Writing code in a covered stack | also load the repo's tailored `stack-*` skills | n/a |

## Phases and gates (Full track, GitHub-native)
| # | Phase | Skill | Exit gate |
|---|---|---|---|
| 1 | Specify | define-requirements-spec | Testable acceptance criteria; **human approves** |
| 2 | Issue | factory-github-flow `issue` | GitHub issue created; spec folder renamed `<issue#>-<slug>` |
| 3 | Design | define-architecture-design | `design.md` (+ ADR if significant); **human approves** if risky |
| 4 | Test plan | define-test-plan | Test cases per AC; integration tests at boundaries |
| 5 | Plan | define-task-breakdown | `tasks.md`: small ordered tasks, each naming its test-case IDs |
| 6 | Branch | factory-github-flow `branch` | Branch `feat/<n>-<slug>` linked to the issue and checked out |
| 7 | Build | build-implement-tdd | All tasks done; unit **and** integration tests green |
| 8 | Self-verify | verify-security-review, verify-static-analysis (+ verify-performance-review if relevant) | No open Blocker or Major findings; after a stack change, `stack_tailor.py check` exits 0 |
| 9 | Document | ship-documentation | README/CHANGELOG/API docs updated |
| 10 | PR | ship-git-workflow + factory-github-flow `pr` | PR open with `Closes #n`; auto-merge off |
| 11 | PR review (**mandatory**) | separate `reviewer` agent (verify-code-review), posted with factory-github-flow `review` | Review of the final commit posted; Blocker and Major fixed; auto-merge on |
| 12 | Merge | **human approves on GitHub** | Required checks green, then GitHub auto-merges and closes the issue |

Steps 2, 6, and 10–12 follow **factory-github-flow**, including parallel
work, watching a PR, and cleanup after the merge. The Fix, Light and Offline
tracks: [references/tracks.md](references/tracks.md).

## State on disk
Keep progress in `docs/specs/<id>-<slug>/` (spec, design, test plan, tasks,
`status.md`), so a fresh session can resume. Layout and id rules:
[references/state-on-disk.md](references/state-on-disk.md).

## Operating rules
- **Explore, plan, code, commit.** No code before the spec gate (Full track).
- **Human-in-the-loop gates.** Stop and ask for approval after spec and,
  for risky changes (data loss, security, public API, infra), after design.
- **Verify, do not assume.** A phase is done only when its commands passed
  in this session; summarize the evidence in `status.md`.
- **Independent review before every merge.** On every track a separate
  reviewer agent reviews the PR; running this workflow is the user's request
  for it, so do not ask again. Only the user can waive it, by merging the PR
  themselves.
- **Small batches.** Several small PRs beat one large one (< 400 lines each).
- **Delegate with narrow roles.** With subagents, use the factory agents
  (`architect`, `implementer`, `reviewer`, ...); reviewers do not edit code.
- **Context hygiene.** Summarize finished phases into `status.md`; reload
  details from files.
- **Be honest.** Report failures, skips and unknowns.

## Definition of done
- [ ] Every gate on the chosen track passed, or was skipped with a stated reason
- [ ] `status.md` records the gate evidence
- [ ] Verify commands green on the final commit
- [ ] Issue, branch and PR in `status.md` (or offline noted)
- [ ] A separate agent's review of the final commit is on the PR
- [ ] PR merged by auto-merge after human approval, or waiting with `status` reported
