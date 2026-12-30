# Spec 0007: cleanup reports accurately and leaves no empty folders

- **Status:** Approved
- **Author:** Claude (factory-workflow) · **Approver:** claudiu-decean · **Date:** 2026-12-30
- **Issue:** https://github.com/claudiu-decean/software_factory/issues/9
- **PR:** <link>

## Problem
When a PR merges at once, `gh` already removes the worktree and the local
branch. `cleanup` then reports `worktree_removed: false`, which is
misleading, and leaves an empty `../<repo>.worktrees/` folder behind.

## Goals
- `cleanup` output says what actually happened.
- No empty worktrees folder is left behind.

## Users and stories
### S1: Accurate cleanup
As a developer, I want cleanup to tell the truth and tidy up, so that I don't wonder whether work was lost.

**Acceptance criteria**
- AC1.1: Given the merged PR's worktree was already removed, when `cleanup` runs, then the output says `"worktree": "already removed"`, and it exits 0.
- AC1.2: Given `cleanup` removed the last worktree under `<main>.worktrees/`, then the empty folder is removed too. A non-empty folder is never touched.
