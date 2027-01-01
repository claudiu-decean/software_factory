# Test plan 0027: keep the agent in the flow

Spec: ./spec.md · Issue: not created yet
Commands: `python3 -m unittest discover -s tests`

| ID | AC | Level | Test | File | Status |
|---|---|---|---|---|---|
| TC1 | AC1 | unit | test_plan_command_checks_spec_and_names_every_phase | tests/test_handoffs.py | planned |
| TC2 | AC2 | unit | test_handoff_step_names_an_existing_skill | tests/test_handoffs.py | planned |
| TC3 | AC3 | unit | test_agents_md_and_bootstrap_template_have_the_flow_rules | tests/test_handoffs.py | planned |
| TC4 | AC4 | unit | test_guard_blocks_direct_create_and_merge | tests/test_pr_guard.py | planned |
| TC5 | AC4 | unit | test_guard_allows_disable_auto_quoted_text_and_bad_input | tests/test_pr_guard.py | planned |
| TC6 | AC4 | integration | test_guard_ignores_repos_without_the_flow (temporary git repos) | tests/test_pr_guard.py | planned |
| TC7 | AC4 | integration | gh_flow.py pr works with the hook on, in a real Claude Code session and a fake `gh` | manual | planned |
| TC8 | AC5 | integration | test_install_and_uninstall_keep_other_settings (temporary HOME) | tests/test_pr_guard.py | planned |
| TC9 | AC4 | manual | the hook refuses `gh pr create` in auto mode and in a subagent | manual | planned |
| TC10 | AC6 | e2e | scenario eval, 5 runs before and 5 after, fake `gh` | evals/scenarios/ | planned |
| TC11 | AC7 | unit | existing validator and listing tests | tests/test_listing_budget.py | planned |
