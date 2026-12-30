# Test plan 0001: GitHub-native feature flow

Spec: ./spec.md · Command: `python3 -m unittest discover -s tests` (fake `gh`, no network)

| ID | AC | Level | Test | File | Status |
|---|---|---|---|---|---|
| TC1 | AC1.1 | integration | test_issue_checklist_mode | tests/test_gh_flow.py | green |
| TC2 | AC1.2 | integration | test_issue_sub_mode_when_many_tasks | tests/test_gh_flow.py | green |
| TC3 | AC1.2 | integration | test_issue_sub_mode_when_parallel_task | tests/test_gh_flow.py | green |
| TC4 | AC1.3 | integration | test_issue_refuses_spec_without_acs | tests/test_gh_flow.py | green |
| TC5 | AC2.1 | integration | test_branch_linked_to_issue | tests/test_gh_flow.py | green |
| TC6 | AC2.1 | integration | test_branch_from_issue_number_and_fix_type | tests/test_gh_flow.py | green |
| TC7 | AC3.1 | manual | define-test-plan eval (evals/define-test-plan.md) | evals/define-test-plan.md | planned |
| TC8 | AC4.1 | integration | test_pr_closes_issue_and_enables_auto_merge | tests/test_gh_flow.py | green |
| TC9 | AC4.1 | integration | test_pr_uses_repo_template_and_warns_without_auto_merge | tests/test_gh_flow.py | green |
| TC10 | AC4.1 | integration | test_draft_pr_skips_auto_merge | tests/test_gh_flow.py | green |
| TC11 | AC4.2 | integration | test_review_never_approves | tests/test_gh_flow.py | green |
| TC12 | AC4.3 | integration | test_status_next_step | tests/test_gh_flow.py | green |
| TC13 | AC4.4 | integration | test_dry_run_calls_nothing | tests/test_gh_flow.py | green |
| TC15 | AC4.1 | integration | test_pr_title_keeps_proper_noun_casing (found while dogfooding) | tests/test_gh_flow.py | green |
| TC16 | AC1.2 | integration | test_issue_resumes_after_partial_failure_without_duplicates (PR #3 review, Major) | tests/test_gh_flow.py | green |
| TC17 | AC1.1 | integration | test_issue_refuses_when_already_complete | tests/test_gh_flow.py | green |
| TC18 | AC4.2 | integration | test_review_falls_back_to_comment_on_own_pr (PR #3 review, Minor) | tests/test_gh_flow.py | green |
| TC14 | all | e2e | This PR itself: issue, linked branch, PR, review, auto-merge on claudiu-decean/software_factory | n/a | red until merged |

The "integration" level here means the real `gh_flow.py` process runs
against a fake `gh` executable on PATH (the process and filesystem boundary).
The network boundary is exercised by TC14.
