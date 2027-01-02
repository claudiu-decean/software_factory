# Test plan: enforce mandatory factory flow

Spec: ./spec.md · Issue: #33
Commands: `python3 scripts/validate.py && python3 scripts/sync.py --check && python3 skills/ship-ci-cd-pipeline/scripts/pin_actions.py --check skills/factory-new-project/templates && python3 -m unittest discover -s tests`

| ID | AC | Level | Test | File | Status |
|---|---|---|---|---|---|
| TC1 | AC1 | unit | `factory-flow.yml` valid YAML, no third-party actions, triggers on `pull_request` and `pull_request_review` | `tests/test_guard_flow.py` | green |
| TC2 | AC1 | unit | `gh_flow.py doctor` reports pass/fail checks and hints (fake `gh`) | `tests/test_guard_flow.py` | green |
| TC3 | AC2 | unit | `.pre-commit-config.yaml` includes `no-commit-to-branch` and `pre-push` hook | `tests/test_guard_flow.py` | green |
| TC4 | AC3 | unit | `guard_flow.py` blocks/allows shell commands and file edits on `main` (CLI + `--git-pre-push`) | `tests/test_guard_flow.py` | green |
| TC5 | AC3 | unit | `guard_flow.py` Antigravity JSON (`decision: deny`, exit 0) and Claude Code JSON (exit 2, stderr) | `tests/test_guard_flow.py` | green |
| TC6 | AC3 | unit | `install_hooks.py` install, idempotent reinstall, preserves user hooks, clean uninstall | `tests/test_guard_flow.py` | green |
| TC7 | AC4 | unit | validator checks descriptions (≤ 140), body words (≤ 900), overlaps, evals, links, script paths | `tests/test_listing_budget.py`, `tests/test_portability.py` | green |
| TC8 | AC5 | integration | `validate.py`, `sync.py --check`, `pin_actions.py --check`, full `unittest` suite incl. `test_install_stacks.py` | repo root | green (note below) |
