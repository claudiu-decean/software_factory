# Tasks 4: Worktree support in the GitHub flow

Verify command: `python3 scripts/validate.py && python3 scripts/sync.py --check && python3 -m unittest discover -s tests`

## T1: branch --worktree [--path]  (covers AC1.1, AC1.2, AC1.3, AC1.4)
- Tests: TC1–TC5
- [x] Fake gh `issue develop` creates the remote branch when FAKE_GH_GIT=1
- [x] Implement in gh_flow.py `cmd_branch`

## T2: cleanup command  (covers AC2.1, AC2.2, AC2.3)
- Tests: TC6–TC8
- [x] Implement `cmd_cleanup` (merged check, dirty check, remove worktree and branch, prune, fast-forward main)

## T3: BEHIND hint in status  (covers AC3.1)
- Tests: TC9
- [x] Extend `cmd_status`

## T4: Docs: factory-github-flow worktree section and pointers in other skills  (covers AC1.1, AC2.2)
- [x] factory-github-flow, define-task-breakdown, build-implement-tdd, ship-git-workflow, factory-workflow; status of spec 2 → Merged

## T5: Verify end to end  (covers all)
- Tests: TC10
