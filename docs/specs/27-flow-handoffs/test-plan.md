# Test plan 0027: keep the agent in the flow

Spec: ./spec.md · Issue: #27
Commands: `python3 -m unittest discover -s tests`

| ID | AC | Level | Test | File | Status |
|---|---|---|---|---|---|
| TC1 | AC1 | unit | test_plan_command_checks_spec_and_names_every_phase_in_order | tests/test_handoffs.py | green |
| TC2 | AC2 | unit | the four hand-off tests | tests/test_handoffs.py | green |
| TC3 | AC3 | unit | the three AGENTS.md and template tests | tests/test_handoffs.py | green |
| TC10 | AC6 | e2e | scenario eval: 5 runs before, 5 after, 3 on the final wording; fake `gh` | scripts/handoff_eval.py | green |
| TC11 | AC7 | unit | existing validator and listing tests | tests/test_listing_budget.py | green |
