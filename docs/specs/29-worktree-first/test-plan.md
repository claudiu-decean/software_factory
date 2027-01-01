# Test plan 0029: start in a worktree before the first file

Spec: ./spec.md
Commands: `python3 -m unittest discover -s tests`

| ID | AC | Level | Test | File | Status |
|---|---|---|---|---|---|
| TC1 | AC1.1 | unit | test_skills_point_to_the_rule_before_they_write | tests/test_gh_flow_worktree.py | green |
| TC2 | AC1.2 | unit | test_the_rule_covers_drafts_and_names_its_exceptions | tests/test_gh_flow_worktree.py | green |
| TC3 | AC1.3 | integration | test_start_in_a_worktree_from_the_first_draft_to_the_cleanup | tests/test_gh_flow_worktree.py | green |
| TC4 | AC1.3 | integration | test_start_in_a_worktree_uses_remote_main_from_any_checkout | tests/test_gh_flow_worktree.py | green |
| TC6 | AC1.2 | unit | test_the_rule_handles_work_that_already_exists | tests/test_gh_flow_worktree.py | green |
| TC7 | AC1.4 | unit | test_the_status_template_has_a_worktree_line | tests/test_gh_flow_worktree.py | green |
| TC8 | AC1.1 | unit | test_plan_starts_in_the_worktree_before_it_creates_the_issue | tests/test_gh_flow_worktree.py | green |
| TC5 | all | e2e | Do agents follow the text? `/plan` in a throwaway repo, before and after | n/a | not run: blocked by the permission check of the session |
