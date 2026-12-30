# Test plan 5: Detailed stack skills that the factory creates itself

Spec: ./spec.md · Issue: #5 · Command: `python3 -m unittest discover -s tests`
"Integration" means the real script runs as a process against a temporary factory tree (or the real repo).

| ID | AC | Level | Test | File | Status |
|---|---|---|---|---|---|
| TC1 | AC1.1 | integration | test_repo_has_all_six_language_skills_with_required_sections | tests/test_stack_skills.py | green |
| TC2 | AC1.2 | unit | test_stack_meta_requires_stack_sources_verified | tests/test_stack_skills.py | green |
| TC3 | AC1.2 | unit | test_stack_meta_rejects_non_https_source_and_bad_date | tests/test_stack_skills.py | green |
| TC4 | AC1.2 | unit | test_framework_skill_requires_framework_and_matching_name | tests/test_stack_skills.py | green |
| TC5 | AC1.2 | unit | test_valid_language_and_framework_meta_pass | tests/test_stack_skills.py | green |
| TC6 | AC1.3 | integration | test_validator_requires_skill_per_scaffold_pack (real validate.py on a temp copy with stack-go removed) | tests/test_stack_skills.py | green |
| TC7 | AC1.3 | integration | test_new_project_points_to_stack_skills_not_old_guides | tests/test_stack_skills.py | green |
| TC8 | AC2.1 | integration | test_coverage_complete_for_python | tests/test_stack_coverage.py | green |
| TC9 | AC2.1 | integration | test_coverage_reports_missing_framework_skill | tests/test_stack_coverage.py | green |
| TC10 | AC2.1 | integration | test_coverage_unknown_language_missing_everything | tests/test_stack_coverage.py | green |
| TC11 | AC2.1 | unit | test_aliases_normalize (ts, golang, c#, kotlin, py) | tests/test_stack_coverage.py | green |
| TC12 | AC2.2 | integration | test_root_from_env_wins | tests/test_stack_coverage.py | green |
| TC13 | AC2.2 | integration | test_root_from_pointer_file | tests/test_stack_coverage.py | green |
| TC14 | AC2.2 | integration | test_root_from_script_realpath_through_symlink | tests/test_stack_coverage.py | green |
| TC15 | AC2.2 | integration | test_install_writes_and_uninstall_removes_pointer (HOME=temp) | tests/test_stack_coverage.py | green |
| TC16 | AC2.3 | integration | test_new_project_and_bootstrap_run_coverage_check (skill text references the script and meta-stack-skill) | tests/test_stack_skills.py | green |
| TC17 | AC3.1, AC3.2 | integration | test_meta_stack_skill_procedure_covers_flow (issue, worktree, sources, eval, PR, continue with draft, pull, reinstall, cleanup) | tests/test_stack_skills.py | green |
| TC19 | AC1.4 | integration | test_pytorch_framework_skill_exists_and_is_detailed | tests/test_stack_skills.py | green |
| TC20 | AC2.2 | integration | test_install_writes_and_uninstall_removes_pointer also asserts the pointer names the main clone, not a linked worktree (found during build) | tests/test_stack_coverage.py | green |
| TC21 | AC2.1 | integration | test_project_level_install_counts_as_installed (PR #7 review) | tests/test_stack_coverage.py | green |
| TC22 | AC2.1 | integration | test_framework_slug_is_a_valid_skill_name (PR #7 review) | tests/test_stack_coverage.py | green |
| TC18 | all | e2e | Scratch python project: install (temp HOME) → pointer = main clone; fastapi reports `stack-python-fastapi` missing; pytorch covered; `install --global --dry-run` lists all stack-* links; `claude -p` lists the 7 stack skills and meta-stack-skill | n/a | green |

## Manual checks
- Skim each stack skill against its cited sources: versions and tool names match, and nothing is invented.
