# Tasks: enforce mandatory factory flow

Spec: ./spec.md · Tests: ./test-plan.md
Verify: `python3 scripts/validate.py && python3 scripts/sync.py --check && python3 skills/ship-ci-cd-pipeline/scripts/pin_actions.py --check skills/factory-new-project/templates && python3 -m unittest discover -s tests`

## T1: Ring 1 — `factory-flow.yml` and `gh_flow.py doctor` (AC1)
- Tests: TC1, TC2
- [x] Add `skills/factory-new-project/templates/common/.github/workflows/factory-flow.yml`
- [x] Add `cmd_doctor` to `skills/factory-github-flow/scripts/gh_flow.py`

## T2: Ring 2 & 3 — pre-commit hooks, `guard_flow.py`, and `install_hooks.py` (AC2, AC3)
- Tests: TC3, TC4, TC5, TC6
- [x] Update `skills/factory-new-project/templates/common/.pre-commit-config.yaml`
- [x] Add `skills/factory-github-flow/scripts/guard_flow.py` and `skills/factory-github-flow/references/guard.md`
- [x] Add `scripts/install_hooks.py` and wire into `scripts/install.sh` and `scripts/uninstall.sh`

## T3: Ring 4 — skill descriptions, evals, `AGENTS.md` templates, and docs (AC4)
- Tests: TC7
- [x] Update `factory-github-flow`, `ship-git-workflow`, and `factory-workflow` SKILL.md
- [x] Update `evals/factory-github-flow.json` and `evals/ship-git-workflow.json`
- [x] Update both `AGENTS.md` templates and `docs/compatibility.md`

## T4: Tests, `sync.py`, and full verification (AC1–AC5)
- Tests: TC1–TC8
- [x] Add `tests/test_guard_flow.py`
- [x] Run `scripts/sync.py`, `validate.py`, `sync.py --check`, `pin_actions.py --check`, and full `unittest` suite

Coverage: AC1 T1, T4 · AC2 T2, T4 · AC3 T2, T4 · AC4 T3, T4 · AC5 T4
