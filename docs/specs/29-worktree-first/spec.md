# Spec 0029: start in a worktree before the first file

- **Status:** Approved (2027-01-01) · **Approver:** claudiu-decean
- **Issue:** https://github.com/claudiu-decean/software_factory/issues/29

## Problem
On 2027-01-01 an agent ran `/plan` and wrote the spec, design and ADR drafts into the main checkout of omni_vision, while a training run and another session were using it. The user stopped it and asked why it had not used a worktree. It was an agent error: the agent knew about the training run and did not load factory-workflow. It was also a gap: the flow creates the branch in step 6, but steps 1 to 5 already write files, and nothing that `/plan` loads mentions worktrees.

## Users and stories
### S1: Keep the main checkout clean
As a user with several sessions and jobs, I want an agent to start in its own worktree, so that its files never appear in a checkout that others use.

**Acceptance criteria**
- AC1.1: Given a skill that can write the first file of a session (factory-workflow, define-requirements-spec, define-architecture-design), then its steps point to the worktree rule before the step that writes.
- AC1.2: Given the rule, then it covers drafts as well as code, and names the exceptions: already in a linked worktree, the user asks for the current checkout, or the work continues the branch checked out there.
- AC1.3: Given another branch is checked out in the main checkout, when the documented command runs, and then `issue`, `branch` and `cleanup` are used as before, then the main checkout keeps its branch and has no new files, and the worktree and branch are removed at the end.
- AC1.4: Given `status.md`, then it has a line for the worktree, or why there is none.

## Non-goals
- `/plan` without an approved spec, and the handoffs between skills (#27).
- A hook that enforces the rule.
