# Test plan 8: Current template baselines, verified by real builds in CI

Spec: ./spec.md · Issue: #8 · Command: `python3 -m unittest discover -s tests` plus CI `stacks`

| ID | AC | Level | Test | File | Status |
|---|---|---|---|---|---|
| TC1 | AC1.1 | e2e | CI `stacks (go)`: Go 1.27 `make lint typecheck test build` | .github/workflows/validate.yml | planned |
| TC2 | AC1.2 | e2e | CI `stacks (typescript-node)`: Node 24, pnpm 12, ESLint 10, TS 6.0, Vitest 5 | .github/workflows/validate.yml | planned |
| TC3 | AC1.3 | e2e | CI `stacks (java-kotlin)`: JDK 25, JUnit 6, Gradle 9.9.4 | .github/workflows/validate.yml | planned |
| TC4 | AC1.4 | e2e | Local: scaffolded python on 3.15 `make setup lint typecheck test build audit` (green), plus CI `stacks (python)` | n/a | green |
| TC5 | AC1.5 | integration | Registry checks for every changed tag and version (Docker Hub, gcr, ghcr, npm, PyPI, Maven, Gradle), and an action-input check at the new tags (0 problems) | scratch scripts, evidence in the PR | green |
| TC6 | AC1.5 | unit | test_upgrade_keeps_branch_tracking_pin | tests/test_pin_actions.py | green |
| TC7 | AC1.5 | unit | test_one_bad_ref_does_not_abort_other_files | tests/test_pin_actions.py | green |
| TC8 | AC2.1 | e2e | CI `stacks (*)`, all 6 green | .github/workflows/validate.yml | planned |
| TC10 | AC2.1 | e2e | Found by the first `stacks` run: Java hello skeleton at 73% coverage (Main untested), fixed with MainTest; TS fresh project failed Prettier (md tables, package.json style, YAML comment spacing), fixed and verified locally on Node 24.24/pnpm 12.31 (`make setup lint typecheck test build` green) | templates | green |
| TC9 | AC2.2 | manual | `protect-main` requires the six `stacks (…)` checks (gh api) | n/a | planned |
