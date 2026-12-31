# Test plan 0000: listing diet

Spec: ./spec.md · Commands: `python3 -m unittest discover -s tests` · `python3 scripts/validate.py` · `python3 scripts/trigger_evals.py`

| ID | AC | Level | Test | File | Status |
|---|---|---|---|---|---|
| TC1 | AC3.1 | unit | test_listing_totals_count_commands | tests/test_listing_budget.py | planned |
| TC2 | AC3.1 | unit | test_global_over_5200_or_worst_over_8000_is_rejected | tests/test_listing_budget.py | planned |
| TC3 | AC1.1 | unit | test_skill_description_limits_140_warn_200_error | tests/test_listing_budget.py | planned |
| TC4 | AC1.2 | unit | test_not_for_clause_only_for_overlap_skills | tests/test_listing_budget.py | planned |
| TC5 | AC2.1, AC2.2 | unit | test_agent_and_command_description_limits | tests/test_listing_budget.py | planned |
| TC6 | AC4.2 | unit | test_body_over_900_words_warns | tests/test_listing_budget.py | planned |
| TC7 | AC1.1, AC2.1, AC2.2, AC3.1 | unit | test_repo_descriptions_and_listing_within_limits | tests/test_listing_budget.py | planned |
| TC8 | AC1.3 | integration | paired trigger evals vs main, 3 runs, changed skills (trigger_evals.py --compare-skills-dir) | scripts/trigger_evals.py | planned |
| TC9 | AC3.2 | integration | test_install_prints_combined_listing_and_warns_over_budget | tests/test_install_stacks.py | planned |
| TC10 | AC4.1 | unit | test_github_flow_and_workflow_bodies_under_900_words_with_linked_references | tests/test_listing_budget.py | planned |
| TC11 | AC5.1, AC5.2 | unit | test_modified_copies_wording_and_action_text | tests/test_stack_tailor.py | planned |
| TC12 | AC5.3 | integration | test_uninstall_keep_messages | tests/test_install_stacks.py | planned |
| TC13 | AC5.4 | integration | test_install_fails_when_manifest_read_fails (+ TC38 asserts modified == []) | tests/test_install_stacks.py | planned |

## Manual checks
- Both packs installed into a temp `$HOME`: combined listing ≤ 7,700 printed by both installers.
