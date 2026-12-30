# Test plan 9: cleanup reports accurately and leaves no empty folders

Spec: ./spec.md · Issue: #9 · Command: `python3 -m unittest discover -s tests`

| ID | AC | Level | Test | File | Status |
|---|---|---|---|---|---|
| TC1 | AC1.1 | integration | test_cleanup_reports_worktree_already_removed | tests/test_gh_flow_worktree.py | green |
| TC2 | AC1.2 | integration | test_cleanup_removes_empty_worktrees_parent (asserted in TC1 and in the existing TC7) | tests/test_gh_flow_worktree.py | green |
| TC3 | AC1.2 | integration | test_cleanup_keeps_non_empty_worktrees_parent | tests/test_gh_flow_worktree.py | green |
| TC15 | AC1.1 | integration | test_cleanup_plain_branch_reports_no_worktree (self-review) | tests/test_gh_flow_worktree.py | green |
| TC16 | n/a (found dogfooding PR #11) | integration | test_branch_type_carries_into_pr_title | tests/test_gh_flow.py | green |
