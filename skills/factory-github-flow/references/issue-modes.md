# Issue modes and re-runs

## Modes
- **Mode `auto`** (the default) uses one issue with a checklist. It switches
  to **sub-issues** (a parent issue plus one sub-issue per task, linked
  through the sub-issues API) when there are **more than 5 tasks** or any
  task is marked `[P]`.

## Re-running
- **Safe to re-run.** The state is saved after every GitHub write. If a run
  fails halfway (network, rate limit), run the same command again: it
  resumes the missing sub-issues and links without creating duplicates. Once
  the issue is complete, it refuses to create another one.

## Issue before tasks
- If tasks do not exist yet, create the issue anyway (checklist mode). Then
  add the task list to the issue body after define-task-breakdown, or rerun
  in `sub` mode on a fresh spec for large work.

## Branches in sub-issue mode
Either use one branch for the parent issue (with a PR that closes all
sub-issues), or one branch and PR per sub-issue: `branch <sub#>`.
