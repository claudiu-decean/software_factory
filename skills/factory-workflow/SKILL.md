---
name: factory-workflow
description: >-
  Master playbook of the software factory. Routes any software task to the
  right lifecycle phase (define, build, verify, ship, operate), enforces the
  quality gates between phases, and keeps work state in docs/specs/<id>/.
  Use when starting a feature, bug fix, or project, when the user says
  "build", "implement end-to-end", "take this from idea to PR", or when it is
  unclear which factory skill applies.
license: MIT
metadata:
  phase: factory
  version: 1.0.0
  inputs: [user request, issue link, or spec id]
  outputs: [docs/specs/<id>/ (spec.md, design.md, tasks.md, status.md)]
  next: [define-requirements-spec, factory-new-project, build-debugging]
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
3. Classify the request with the routing table below.

## Routing table
| Request looks like | Start at | Track |
|---|---|---|
| "New project / new repo / start from scratch" | factory-new-project | Greenfield |
| New feature, story, epic | define-requirements-spec | Full |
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

## Phases and gates (Full track)
| # | Phase | Skill | Exit gate |
|---|---|---|---|
| 1 | Specify | define-requirements-spec | `spec.md` has testable acceptance criteria; **human approves** |
| 2 | Design | define-architecture-design | `design.md` (+ ADR if a significant decision); **human approves** if risky |
| 3 | Plan | define-task-breakdown | `tasks.md`: every task small, ordered, with a verify step |
| 4 | Build | build-implement-tdd | All tasks done; verify commands green |
| 5 | Verify | verify-code-review, verify-security-review, verify-static-analysis (+ verify-testing-strategy / verify-performance-review when relevant) | No open blocker/major findings |
| 6 | Document | ship-documentation | README/CHANGELOG/API docs updated |
| 7 | Ship | ship-git-workflow | PR opened with template filled, CI green |

Fix track: debugging, then implement-tdd (regression test first), then
code-review, then git-workflow. Light track: refactoring, then code-review,
then git-workflow.

## State on disk
Keep progress in files, not only in context, so any agent (or a fresh
session) can resume:
```
docs/specs/<id>-<slug>/
  spec.md     # phase 1
  design.md   # phase 2
  tasks.md    # phase 3, checkboxes updated as you go
  status.md   # current phase, gate results, open questions, decisions
```
`<id>` is an issue number, or the next free 4-digit number. Template:
[references/status-template.md](references/status-template.md).

## Operating rules
- **Explore, then plan, then code, then commit.** Do not write code before
  the spec gate on the Full track.
- **Human-in-the-loop gates.** Stop and ask for approval after spec and,
  for risky changes (data loss, security, public API, infra), after design.
- **Verify, do not assume.** A phase is done only when its commands ran and
  passed in this session. Paste the evidence (summary of output) into
  `status.md`.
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
- [ ] PR (or handoff summary) links the spec and lists any follow-ups
