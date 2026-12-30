# Test plan 20: code review checks for over-engineering and unneeded changes

| ID | AC | Level | Test | Status |
|---|---|---|---|---|
| TC1 | AC1.1, AC1.2, AC1.3, AC2.1 | unit | `tests/test_review_simplicity.py`: check, severity, template Intent fit line, DoD item, TDD rule present | pass (5 tests) |
| TC2 | AC3.1 | unit | `scripts/validate.py` 0 errors; validator listing check ≤ 8,000 chars | pass (0 errors; listing 7,049 chars) |
| TC3 | AC3.2 | integration | `scripts/trigger_evals.py --skills verify-code-review,build-refactoring --compare-skills-dir <main>/skills` passes | pass (paired, 3 runs: trigger 62% → 71%, false 0% → 0%) |
| TC4 | AC1.4 | manual / e2e | reviewer agent on `sample.diff` (unused config flag + unrelated rename) flags both and proposes removal | pass (both flagged, plus dead None check) |
