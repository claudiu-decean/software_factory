# Test plan 4: Worktree support in the GitHub flow

Spec: ./spec.md · Issue: #4 · Command: `python3 -m unittest discover -s tests`
"Integration" means the real `gh_flow.py` process, **real git** (bare origin + clone in temp dirs), and the fake `gh`.

| ID | AC | Level | Test | File | Status |
|---|---|---|---|---|---|
| TC1 | AC1.1 | integration | test_branch_worktree_default_path | tests/test_gh_flow_worktree.py | green |
| TC2 | AC1.1 | integration | test_branch_worktree_does_not_switch_current_checkout | tests/test_gh_flow_worktree.py | green |
| TC3 | AC1.2 | integration | test_branch_worktree_custom_path | tests/test_gh_flow_worktree.py | green |
| TC4 | AC1.3 | integration | test_branch_worktree_recorded_in_state_and_status (asserted inside TC1) | tests/test_gh_flow_worktree.py | green |
| TC5 | AC1.4 | integration | test_branch_worktree_refuses_existing_path | tests/test_gh_flow_worktree.py | green |
| TC6 | AC2.1 | integration | test_cleanup_refuses_unmerged_pr | tests/test_gh_flow_worktree.py | green |
| TC7 | AC2.2 | integration | test_cleanup_after_merge_removes_worktree_and_branch | tests/test_gh_flow_worktree.py | green |
| TC8 | AC2.3 | integration | test_cleanup_refuses_dirty_worktree_without_force | tests/test_gh_flow_worktree.py | green |
| TC9 | AC3.1 | integration | test_status_behind_suggests_update_branch | tests/test_gh_flow.py | green |
| TC11 | AC2.2 | integration | test_cleanup_from_inside_the_worktree (PR #6 review) | tests/test_gh_flow_worktree.py | green |
| TC12 | AC1.1 | integration | test_branch_worktree_reuses_existing_local_branch (PR #6 review) | tests/test_gh_flow_worktree.py | green |
| TC10 | all | e2e | Branch for issue #5 created with `--worktree` on the real repo (green: linked on #5, worktree at ../software_factory.worktrees/5-stack-skills); cleanup verified after merge | n/a | green |
