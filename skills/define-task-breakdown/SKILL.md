---
name: define-task-breakdown
description: >-
  Breaks an approved design into small ordered TDD tasks in tasks.md. Use for
  break down, tasks, or an implementation plan.
license: MIT
metadata:
  phase: define
  version: 1.0.0
  inputs: spec.md, design.md, test-plan.md
  outputs: docs/specs/<id>/tasks.md
  next: build-implement-tdd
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
6. **Mark parallelism.** Tag independent tasks `[P]` so several agents can
   work on them at once. A `[P]` task, or more than 5 tasks, makes
   **factory-github-flow** use sub-issues.
7. **Coverage check.** Every AC maps to at least one task; every task maps
   to an AC or to an enabling need (setup, refactor). List orphans.
8. **Hand off.** Once the user approves, even with a plain "ok", continue with
   factory-github-flow (`issue` if there is none yet, then `branch`), then
   build-implement-tdd. If you skip one, say which and why.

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
