---
name: factory-workflow
description: >-
  Master playbook: routes a task to its phase, enforces the gates, keeps state
  in docs/specs. Use for taking work from idea to PR, or when unsure which
  skill applies. Not for one coding task (use build-implement-tdd).
license: MIT
metadata:
  phase: factory
  version: 1.0.0
  inputs: user request, issue link, or spec id
  outputs: docs/specs/<id>/ (spec.md, design.md, tasks.md, status.md)
  next: define-requirements-spec, factory-github-flow, factory-new-project, build-debugging
---

# Factory workflow

The factory turns a request into shipped, verified software through a fixed
sequence of phases. Each phase has one owning skill and an exit gate. Never
skip a gate silently; if you skip one, say so and say why.

## When to use / when not
- Use: any non-trivial change (more than ~1 file or ~30 lines), any new
  project, any request that spans more than one phase.
- Do not use: one-line fixes, pure questions, or when the user asked for a
  single specific skill. Go straight to that skill.

## Step 0: Orient (always)
1. Read the nearest `AGENTS.md` (and any nested one for the touched area).
   If none exists, run **factory-bootstrap** first.
2. Find the project's verify commands (`make lint test build` or what
   `AGENTS.md` lists). You will run them at every gate.
3. **Stack tailoring check.** Run
   `python3 ../factory-bootstrap/scripts/stack_tailor.py check`. On drift
   (exit 1: a stack skill missing, unneeded or stale), run `apply`, tell the
   user what was added or removed, and note it under Decisions in `status.md`.
   Copies listed as `modified` (edited in the repo) are never changed: ask
   the user whether to send the edit to the factory or `exclude` the skill.
   Repeat it whenever the work adds or removes a language, framework or
   dependency manifest (a stack change).
4. Classify the request with the routing table below.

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
| Language or framework the factory has no `stack-*` skill for | meta-stack-skill | Factory PR (then continue) |
| Writing code in a covered stack | load the repo's tailored `stack-<lang>` (+ `stack-<lang>-<framework>`) alongside the phase skill | n/a |

## Phases and gates (Full track, GitHub-native)
| # | Phase | Skill | Exit gate |
|---|---|---|---|
| 1 | Specify | define-requirements-spec | `spec.md` has testable acceptance criteria; **human approves** |
| 2 | Issue | factory-github-flow `issue` | GitHub issue created (AC checklist, or sub-issues if > 5 tasks or any `[P]`); spec folder renamed `<issue#>-<slug>` |
| 3 | Design | define-architecture-design | `design.md` (+ ADR if significant); **human approves** if risky |
| 4 | Test plan | define-test-plan | `test-plan.md`: test cases per AC; boundary ACs have integration tests |
| 5 | Plan | define-task-breakdown | `tasks.md`: small ordered tasks, each naming its test-case IDs |
| 6 | Branch | factory-github-flow `branch` | Branch `feat/<n>-<slug>` linked to the issue and checked out |
| 7 | Build | build-implement-tdd | All tasks done; unit **and** integration tests green; test plan statuses `green` |
| 8 | Self-verify | verify-security-review, verify-static-analysis (+ verify-performance-review when relevant) | No open Blocker or Major findings locally; if the diff touches a stack marker or dependency manifest, `stack_tailor.py check` exits 0 |
| 9 | Document | ship-documentation | README/CHANGELOG/API docs updated |
| 10 | PR | ship-git-workflow + factory-github-flow `pr` | PR open with `Closes #n` and the test plan; auto-merge still off |
| 11 | PR review (**mandatory**) | separate `reviewer` agent with verify-code-review, then factory-github-flow `review` | Review of the final commit posted; Blocker and Major findings fixed; then auto-merge enabled |
| 12 | Merge | **human approves on GitHub** | Required checks green, then GitHub auto-merges and closes the issue |

Steps 2, 6, and 10–12 follow **factory-github-flow**, including parallel
work, watching a PR, and cleanup after the merge.

**Fix track:** build-debugging (reproduce) → `issue --type fix` (or use the
existing bug issue) → `branch <issue#> --type fix` → build-implement-tdd
(regression test first) → `pr` → agent PR review → auto-merge on → human approval.
**Light track:** build-refactoring → issue optional → `branch` → `pr` →
agent PR review → auto-merge on.

**Offline track** (no GitHub, or the user opts out): run the same phases,
but skip steps 2, 6, and 12. Do the review locally (verify-code-review on
the branch diff), then hand off with ship-git-workflow. Record "offline" in
`status.md`.

## State on disk
Keep progress in files, not only in context, so any agent (or a fresh
session) can resume:
```
docs/specs/<id>-<slug>/
  spec.md            # phase 1 (Issue / PR links filled in automatically)
  design.md          # phase 3
  test-plan.md       # phase 4, status column updated during build
  tasks.md           # phase 5, checkboxes updated as you go
  status.md          # current phase, gate log, decisions, issue/branch/PR links
  .github-flow.json  # issue, sub-issues, branch, PR (written by gh_flow.py)
```
Before the issue exists, `<id>` is the next free 4-digit number. After the
issue phase, it is the issue number. Template:
[references/status-template.md](references/status-template.md).

## Operating rules
- **Explore, then plan, then code, then commit.** Do not write code before
  the spec gate on the Full track.
- **Human-in-the-loop gates.** Stop and ask for approval after spec and,
  for risky changes (data loss, security, public API, infra), after design.
- **Verify, do not assume.** A phase is done only when its commands ran and
  passed in this session. Paste the evidence (summary of output) into
  `status.md`.
- **Independent review before every merge.** On every track, a separate
  reviewer agent reviews the PR; the author's own check does not count. Running
  this workflow is the user's request for that agent, so do not skip it or ask
  again. Only the user can waive it, by merging the PR themselves.
- **Small batches.** Prefer several small PRs over one large one; aim for
  < 400 changed lines per PR.
- **Delegate with narrow roles.** If the tool supports subagents, use the
  factory agents (`architect`, `implementer`, `reviewer`, `security-auditor`,
  ...) with least-privilege tools. Reviewers do not edit code.
- **Context hygiene.** Summarize finished phases into `status.md` and drop
  details from working memory; reload from files when needed.
- **Be honest.** Report failing checks, skipped steps, and unknowns plainly.

## Definition of done
- [ ] Every gate on the chosen track passed, or was skipped with a stated reason
- [ ] `status.md` records the gate evidence
- [ ] Verify commands green on the final commit
- [ ] Issue, linked branch, and PR recorded in `status.md` (or the offline track is noted)
- [ ] A separate agent's review of the final commit is on the PR
- [ ] PR merged by auto-merge after human approval (or waiting, with `status` reported)
