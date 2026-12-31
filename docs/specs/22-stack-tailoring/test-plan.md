# Test plan 0000: tailor stack skills to each project

Spec: ./spec.md · Issue: (filled by gh_flow.py issue)
Commands: `python3 -m unittest discover -s tests` (unit and integration) · `python3 scripts/validate.py`

| ID | AC | Level | Test | File | Status |
|---|---|---|---|---|---|
| TC1 | AC4.1 | unit | test_stack_skill_without_marker_entry_is_rejected | tests/test_stack_tailor.py | green |
| TC2 | AC4.1 | unit | test_marker_entry_without_skill_or_bad_requires_is_rejected | tests/test_stack_tailor.py | green |
| TC3 | AC2.1 | integration | test_detect_maps_each_marker_to_its_skill_with_evidence | tests/test_stack_tailor.py | green |
| TC4 | AC2.1 | integration | test_detect_skips_vendored_build_tailored_and_outside_symlinks | tests/test_stack_tailor.py | green |
| TC5 | AC2.2 | unit | test_torch_dependency_adds_pytorch_and_python_but_torchvision_does_not | tests/test_stack_tailor.py | green |
| TC6 | AC2.1 | integration | test_detect_monorepo_reports_every_stack | tests/test_stack_tailor.py | green |
| TC7 | AC2.3 | integration | test_apply_copies_wanted_skills_and_writes_manifest | tests/test_stack_tailor.py | green |
| TC8 | AC2.3 | integration | test_apply_tools_auto_uses_existing_folders_and_stores_choice | tests/test_stack_tailor.py | green |
| TC9 | AC2.4 | unit | test_include_exclude_override_detection_and_framework_pulls_language | tests/test_stack_tailor.py | green |
| TC10 | AC2.3, NFR-safety | integration | test_apply_dry_run_writes_nothing_and_bad_names_are_refused | tests/test_stack_tailor.py | green |
| TC11 | AC3.1 | integration | test_check_exit_codes_and_one_json_line | tests/test_stack_tailor.py | green |
| TC12 | AC3.2 | integration | test_check_reports_added_go_missing_and_dropped_torch_unneeded | tests/test_stack_tailor.py | green |
| TC13 | AC3.3 | integration | test_apply_refreshes_stale_and_removes_unneeded_it_created | tests/test_stack_tailor.py | green |
| TC14 | AC3.3, NFR-safety | integration | test_apply_keeps_modified_copies_and_no_prune_keeps_unneeded | tests/test_stack_tailor.py | green |
| TC15 | AC3.3 | integration | test_untracked_identical_copy_is_adopted_and_differing_is_reported | tests/test_stack_tailor.py | green |
| TC16 | AC1.1 | integration | test_global_install_links_no_stack_skills_unless_with_stacks | tests/test_install_stacks.py | green |
| TC17 | AC1.2 | integration | test_global_reinstall_prunes_recorded_stack_links_only | tests/test_install_stacks.py | green |
| TC18 | AC1.3 | integration | test_project_install_tailors_and_uninstall_removes_it | tests/test_install_stacks.py | green |
| TC19 | AC4.2 | integration | test_coverage_counts_project_copies_and_advises_apply | tests/test_stack_coverage.py | green |
| TC20 | AC4.3 | unit | test_global_and_worst_project_listing_within_budget | tests/test_listing_budget.py | green |
| TC21 | AC2.5 | unit | test_bootstrap_and_new_project_run_apply | tests/test_stack_tailor.py | green |
| TC22 | AC3.4 | unit | test_workflow_checks_at_task_start_and_self_verify | tests/test_stack_tailor.py | green |
| TC23 | AC3.5 | unit | test_agents_templates_tell_agents_to_recheck_after_stack_change | tests/test_stack_tailor.py | green |
| TC24 | AC3.6, AC4.1 | unit | test_change_making_skills_have_recheck_rule_and_meta_adds_marker | tests/test_stack_tailor.py | green |
| TC25 | NFR-cost | integration | test_check_on_10k_file_repo_under_one_second | tests/test_stack_tailor.py | green |
| TC26 | NFR-portability | unit | test_stack_tailor_works_through_symlinked_install | tests/test_stack_tailor.py | green |
| TC27 | AC3.1, AC3.3 (review #23) | integration | test_unwanted_untracked_factory_copies_are_pruned | tests/test_stack_tailor.py | green |
| TC28 | AC3.1 (review #23) | integration | test_edited_unneeded_copy_needs_a_human_not_apply | tests/test_stack_tailor.py | green |
| TC29 | AC3.1 (review #23) | integration | test_edited_copy_missing_from_second_folder_is_not_drift | tests/test_stack_tailor.py | green |
| TC30 | AC2.4 (review #23) | integration | test_exclude_silences_a_name_and_foreign_skills_are_ignored | tests/test_stack_tailor.py | green |
| TC31 | AC3.3 (review #23) | integration | test_symlinked_copies_are_replaced_or_removed | tests/test_stack_tailor.py | green |
| TC32 | NFR-safety (review #23) | integration | test_malformed_manifest_is_a_usage_error | tests/test_stack_tailor.py | green |
| TC33 | AC2.1 (review #23) | integration | test_fixture_folders_are_not_markers | tests/test_stack_tailor.py | green |
| TC34 | NFR-safety (review #23) | integration | test_project_uninstall_keeps_files_tailoring_did_not_create | tests/test_install_stacks.py | green |
| TC35 | AC1.3 (review #23) | integration | test_project_install_fails_when_tailoring_fails | tests/test_install_stacks.py | green |
| TC36 | AC1.2 (review #23) | integration | test_global_prune_reports_a_differing_copy_it_keeps | tests/test_install_stacks.py | green |
| TC37 | AC1.2 (review #23) | integration | test_global_prune_dry_run_writes_nothing | tests/test_install_stacks.py | green |
| TC38 | AC3.3 (review 2, #23) | integration | test_stale_copy_with_a_missing_folder_is_refreshed_everywhere | tests/test_stack_tailor.py | green |
| TC39 | AC3.2 (review 2, #23) | integration | test_tracked_skill_removed_from_the_factory_is_pruned | tests/test_stack_tailor.py | green |
| TC40 | AC3.1 (review 2, #23) | integration | test_differing_copy_action_says_it_may_be_an_older_version | tests/test_stack_tailor.py | green |
| TC41 | NFR-safety (review 2, #23) | integration | test_uninstall_keeps_a_tailoring_file_the_user_customised | tests/test_install_stacks.py | green |

## Fixtures and test data
- `fake_factory()` as in tests/test_stack_coverage.py, extended with `stack-markers.json` and skill folders with a file each.
- Temp project repos built per test (marker files, `node_modules/`, a symlink outside the repo, `requirements.txt` with `torch>=2` or `torchvision`).
- Temp `$HOME` for installer tests; `SOFTWARE_FACTORY_ROOT` unset; tests run from the temp dir (stack_coverage tests do the same).

## Manual checks
- T10: one `claude -p` session in a temp repo with factory-workflow runs `check` at task start and applies drift.
- Listing before and after, recorded in status.md.

## Open questions
- None.
