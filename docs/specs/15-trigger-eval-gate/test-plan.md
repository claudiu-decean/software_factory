# Test plan 15: trigger-eval gate, honest runner, merge-gate warning

Spec: ./spec.md · Issue: #15 · Command: `python3 -m unittest discover -s tests`
IDs continue from TC42 (#10), because the tests share files.

| ID | AC | Level | Test | File | Status |
|---|---|---|---|---|---|
| TC43 | AC2.1 | integration | test_timeout_is_an_error_not_a_miss | tests/test_trigger_evals.py | green |
| TC44 | AC2.1 | integration | test_api_error_result_and_early_exit_are_errors | tests/test_trigger_evals.py | green |
| TC45 | AC2.1 | integration | test_exit_2_when_most_probes_error_but_not_below_half | tests/test_trigger_evals.py | green |
| TC46 | AC2.2 | integration | test_table_lists_errors_with_stderr_tail | tests/test_trigger_evals.py | green |
| TC47 | AC2.3 | integration | test_large_stderr_does_not_block (1 MB before any stdout) | tests/test_trigger_evals.py | green |
| TC48 | AC1.2 | integration | test_runs_repeats_prompts_and_reports_the_mean | tests/test_trigger_evals.py | green |
| TC49 | AC1.1 | integration | test_compare_interleaves_base_and_pr | tests/test_trigger_evals.py | green |
| TC50 | AC1.1 | unit | test_gate_tolerance_boundaries (trigger drop, false rise, exactly 5 points passes) | tests/test_trigger_evals.py | green |
| TC51 | AC1.1 | unit | test_compare_skips_new_skills_and_unpaired_errors | tests/test_trigger_evals.py | green |
| TC52 | AC1.1 | integration | test_compare_passes_below_80_percent_when_not_worse | tests/test_trigger_evals.py | green |
| TC53 | AC1.1, AC1.2 | unit | test_workflow_compares_with_base_and_model_is_configurable (updates TC42) | tests/test_trigger_evals.py | green |
| TC54 | AC3.1 | integration | test_status_warns_when_no_approval_required | tests/test_gh_flow.py | green |
| TC55 | AC3.1 | integration | test_pr_warns_when_no_approval_required | tests/test_gh_flow.py | green |
| TC56 | AC3.1 | integration | test_status_waits_when_rules_or_review_decision_require_approval | tests/test_gh_flow.py | green |
| TC57 | AC3.1 | integration | test_rules_lookup_failure_falls_back_to_review_decision | tests/test_gh_flow.py | green |
| TC58 | AC4.1 | unit | test_description_warning_and_error_limits | tests/test_listing_budget.py | green |
| TC59 | AC4.2 | unit | test_long_reference_needs_contents (100 and 101 lines) | tests/test_context_budget.py | green |
| TC60 | AC4.4 | unit | test_self_expecting_near_miss_message | tests/test_trigger_evals.py | green |
| TC61 | AC4.3, AC4.4 | manual | Read the two docs against the cited pages | docs/compatibility.md, evals/README.md | green |
| TC62 | AC1.1 | unit | test_a_skill_losing_two_prompts_worth_fails_the_gate | tests/test_trigger_evals.py | green |
| TC63 | AC2.1 | integration | test_too_few_comparable_probes_is_not_a_pass | tests/test_trigger_evals.py | green |
| TC64 | AC2.1 | integration | test_clean_exit_without_a_result_is_an_error | tests/test_trigger_evals.py | green |
| TC65 | AC1.1 | integration | test_tolerance_outside_0_to_1_is_rejected | tests/test_trigger_evals.py | green |
| TC66 | AC2.3 | integration | test_timeout_kills_the_probes_children_too | tests/test_trigger_evals.py | green |
| TC67 | n/a (review) | integration | test_signals_do_not_leave_probes_running | tests/test_trigger_evals.py | green |
| TC68 | AC3.1 | integration | test_pr_survives_a_failed_view_and_records_the_pr | tests/test_gh_flow.py | green |
| TC69 | AC3.1 | integration | test_unread_rules_are_not_reported_as_0_approvals | tests/test_gh_flow.py | green |
| TC70 | AC3.1 | integration | test_warning_does_not_claim_auto_merge_when_it_is_off | tests/test_gh_flow.py | green |
