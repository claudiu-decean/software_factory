# Spec 0002: Worktree support in the GitHub flow

- **Status:** Approved
- **Author:** Claude (factory-workflow) · **Approver:** claudiu-decean · **Date:** 2026-12-30
- **Issue:** https://github.com/claudiu-decean/software_factory/issues/4
- **PR:** <link>

## Problem
`gh_flow.py branch` always checks out the issue branch in the current folder.
Parallel agents, for example one per sub-issue, cannot work at the same time
without stepping on each other. A human's main checkout gets switched away
under them. After a merge, nothing cleans up local branches.

PR #3 also showed that a PR left behind `main` stalls auto-merge, and that
`status` gave no hint about it.

## Goals
- An issue-linked branch can be checked out in its own worktree, outside the
  repository folder.
- After a merge, a single command removes the worktree and branch and syncs
  `main`.
- `status` explains a stalled auto-merge caused by the branch being behind.

## Non-goals
- Managing worktrees for branches that are not linked to an issue.
- Tool-specific orchestration of parallel agents (the docs point to native
  options only).

## Users and stories
### S1: Branch in a worktree
As an agent or developer, I want `branch --worktree` to create the
issue-linked branch in a separate worktree, so that several issues can be
worked on in parallel and my main checkout stays untouched.

**Acceptance criteria**
- AC1.1: Given an issue, when `gh_flow.py branch <target> --worktree` runs, then the branch is created linked to the issue (no checkout in the current folder) and checked out in `../<repo>.worktrees/<n>-<slug>`.
- AC1.2: Given `--path DIR`, when `branch --worktree` runs, then the worktree is created at DIR.
- AC1.3: Given a worktree was created, then its path is recorded in `.github-flow.json` and `status.md`.
- AC1.4: Given the worktree path already exists, when `branch --worktree` runs, then it fails with a clear error and changes nothing.

### S2: Cleanup after merge
As a developer, I want `cleanup` to tidy up once the PR is merged, so that stale worktrees and branches do not pile up.

**Acceptance criteria**
- AC2.1: Given the PR is not merged, when `gh_flow.py cleanup` runs, then it refuses and removes nothing.
- AC2.2: Given the PR is merged and the worktree is clean, when `cleanup` runs, then the worktree and the local branch are removed, remote-tracking refs are pruned, and `main` is fast-forwarded if it is checked out.
- AC2.3: Given the worktree has uncommitted changes, when `cleanup` runs without `--force`, then it refuses and lists the problem.

### S3: Behind-main hint
As a developer, I want `status` to tell me when the PR is behind `main`, so that I know auto-merge is waiting for a rebase.

**Acceptance criteria**
- AC3.1: Given `mergeStateStatus` is BEHIND, when `status` runs, then `next` says to run `gh pr update-branch <n> --rebase`, and notes that the gh `workflow` scope is needed if the PR touches `.github/workflows/`.

## Non-functional requirements
| Area | Requirement |
|---|---|
| Portability | Stdlib Python 3.9; plain git commands; works with any agent tool |
| Safety | Never deletes unmerged or dirty work without `--force` |
| Testability | Tested with real git repos in temp dirs plus the fake `gh` |

## Open questions
| # | Question | Owner | Due |
|---|---|---|---|
