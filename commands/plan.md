---
description: Design a spec, create its issue, break it into TDD tasks
argument-hint: "<spec id or path>"
---

Plan spec $ARGUMENTS, in this order:

1. Before anything is written, go to the worktree of this spec, or start one:
   factory-github-flow, `references/worktrees.md`.
2. Check that there is an approved spec. If not, stop and suggest /spec: do not
   write the spec and the design in one go.
3. If the spec has no issue yet, create it with factory-github-flow `issue`
   (skip it, and say so, if the repo is not on GitHub).
4. define-architecture-design: design.md, and ADRs if needed. Stop for approval
   if the change is risky.
5. define-test-plan: test-plan.md. Then define-task-breakdown: tasks.md.
6. End by naming the next steps: factory-github-flow `branch`, then
   build-implement-tdd. Any approval, even a plain "ok", means: continue there.
