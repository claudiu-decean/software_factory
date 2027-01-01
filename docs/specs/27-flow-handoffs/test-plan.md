# Test plan 0027: keep the agent in the flow

Spec: ./spec.md · Issue: #27
Commands: `python3 -m unittest discover -s tests`

| ID | AC | Level | Test | File | Status |
|---|---|---|---|---|---|
| TC1 | AC1 | unit | test_plan_command_checks_spec_and_names_every_phase_in_order | tests/test_handoffs.py | green |
| TC2 | AC2 | unit | test_handoff_step_names_an_existing_skill | tests/test_handoffs.py | green |
| TC3 | AC3 | unit | test_agents_md_and_templates_have_the_flow_rules | tests/test_handoffs.py | green |
| TC10 | AC6 | e2e | scenario eval, 5 runs before and 5 after, fake `gh` | scripts/handoff_eval.py | green |
| TC11 | AC7 | unit | existing validator and listing tests | tests/test_listing_budget.py | green |
