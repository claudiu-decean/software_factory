---
name: define-task-breakdown
description: >-
  Breaks an approved spec and design into a small, ordered, independently
  verifiable task list (tasks.md) that an agent or developer can execute one
  task at a time with TDD. Each task has scope, files, a test to write first,
  and a verify command. Use after design approval, before coding, or when the
  user says "plan", "break down", "tasks", or "implementation plan".
license: MIT
metadata:
  phase: define
  version: 1.0.0
  inputs: [spec.md, design.md, test-plan.md]
  outputs: [docs/specs/<id>/tasks.md]
  next: [build-implement-tdd]
---

# Task breakdown

## Procedure
1. Read `spec.md` and `design.md`. List every acceptance criterion (AC).
2. **Slice vertically.** Prefer tasks that deliver a thin end-to-end slice
   over horizontal layers ("all models, then all APIs").
3. **Size.** Each task should take roughly 30–120 minutes of work, touch a
   few files, and end in a green, committable state. Split anything bigger.
4. **Order** by dependency, then by risk. Do the riskiest and most uncertain
   work first. Put migrations and interfaces before their consumers.
5. **Specify each task** with [templates/tasks.md](templates/tasks.md):
   goal, ACs covered, the **test-case IDs from `test-plan.md`** it must turn
   green (including integration tests), files likely touched, the verify
   command, and the done check.
6. **Mark parallelism.** Tag tasks that are independent with `[P]` so
   multiple agents can work on them at once, each in its own worktree
   (`gh_flow.py branch <sub-issue#> --worktree`). A
   `[P]` task, or more than 5 tasks, makes factory-github-flow use
   **sub-issues** (one issue, branch, and PR per task).
7. **Coverage check.** Every AC maps to at least one task; every task maps
   to an AC or to an enabling need (setup, refactor). List orphans.

## Rules
- No task says "and also refactor X". Make it its own task.
- Include tasks for docs, observability, and feature flags; they are not
  optional extras.
- The last task is always "Verify all ACs end-to-end and update docs".

## Definition of done
- [ ] Every AC is covered by at least one task
- [ ] Every task lists its test-case IDs and a verify command
- [ ] Every test case in `test-plan.md` is owned by a task
- [ ] Order and dependencies are explicit; parallel tasks are tagged `[P]`
