# Test plan 10: Token budget and quality recommendations

Spec: ./spec.md · Issue: #10 · Command: `python3 -m unittest discover -s tests` plus `scripts/trigger_evals.py`

| ID | AC | Level | Test | File | Status |
|---|---|---|---|---|---|
| TC1 | AC1.1 | unit | test_repo_listing_and_descriptions_within_budget (≤ 8,000 chars, ≤ 500 each, no `<>`) | tests/test_validate_rules.py | green |
| TC2 | AC1.2 | unit | DescriptionBudgetTest (350/500, stack 250, `<>`, trigger) | tests/test_validate_rules.py | green |
| TC3 | AC1.2 | unit | test_reference_over_100_lines_needs_contents, test_agent_preload_limit | tests/test_validate_rules.py | green |
| TC4 | AC1.3 | e2e | trigger_evals near-miss queries for 11 overlap pairs: false-trigger rate 0% | evals/*.json | green |
| TC5 | AC2.1 | unit | SyncAgentsTest (≤ 2 preloads, Claude YAML list, Skill tool, prompts name all skills) | tests/test_sync_agents.py | green |
| TC6 | AC2.2 | manual | Only factory-github-flow describes the flow; others point to it; worktree and solo-repo detail in references/ | skills/*/SKILL.md | green |
| TC7 | AC2.3 | unit | test_pytorch_framework_skill_exists_and_is_detailed (body ≤ 200 lines, topics in references) | tests/test_stack_skills.py | green |
| TC8 | AC2.4 | integration | CompactOutputTest (stack_coverage one line, no paths; gh_flow compact) | tests/test_stack_coverage.py | green |
| TC9 | AC3.1 | unit | ScriptPathTest (4 supported forms resolve; missing and ambiguous fail) and the validator over the repo | tests/test_validate_rules.py | green |
| TC10 | AC3.2 | manual | meta-stack-skill has no `$EDITOR` step | skills/meta-stack-skill/SKILL.md | green |
| TC11 | AC3.3 | unit | test_metadata_values_must_be_strings, test_meta_list_splits_comma_strings; stack and coverage tests still pass | tests/ | green |
| TC12 | AC3.4 | manual | compatibility.md: Claude 1% budget, Codex 0.176 names-only, Copilot locations (official sources); AGENTS templates name the skills | docs/, templates | green |
| TC13 | AC4.1 | unit | test_eval_file_shape plus the validator over all 34 evals | tests/test_validate_rules.py | green |
| TC14 | AC4.2 | integration | TriggerEvalsTest with a fake `claude` (shared query runs once, rates, failures) | tests/test_trigger_evals.py | green |
| TC15 | AC4.3 | integration | test_paired_compare_fails_only_on_regression (PR skills vs base, one interleaved run); trigger-evals.yml skips without the secret | tests/test_trigger_evals.py, CI | green |
