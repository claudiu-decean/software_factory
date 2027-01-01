# Tasks 0027: keep the agent in the flow

Spec: ./spec.md · Design: ./design.md · Tests: ./test-plan.md
Verify (all tasks): `python3 scripts/validate.py && python3 scripts/sync.py --check && python3 -m unittest discover -s tests`

## T1: Measure the problem first (AC6)
- Tests: TC10, before side
- [ ] Scenario: a temporary repo with an approved plan, a fake `gh`, and the message "Agree". Count runs that use `gh_flow.py` and ask for a reviewer
- [ ] Run 5 times on `main` and record the result
- Depends on: none

## T2: Handoffs in commands, skills and AGENTS.md (AC1, AC2, AC3, AC7)
- Tests: TC1, TC2, TC3, TC11
- [ ] Failing tests, then edit `commands/plan.md`, the three skills, AGENTS.md and the bootstrap template; run `sync.py`
- Depends on: T1

## T3: Measure again and decide on the hook (AC6)
- Tests: TC10, after side
- [ ] Run 5 times. Report both results to the user; continue with T4 only if they agree
- Depends on: T2

## T4: The guard hook and its installer (AC4, AC5)
- Tests: TC4, TC5, TC6, TC7, TC8, TC9
- [ ] Failing tests, then `hooks/pr_guard.py`, `install.sh --with-hooks`, `uninstall.sh`
- Depends on: T3

## T5: Verify all ACs end-to-end and update docs
- [ ] Full suite, README, `docs/compatibility.md` (hook is Claude Code only), evidence in `status.md`
- Depends on: T2, T4

Coverage: AC1–AC3 T2 · AC4, AC5 T4 · AC6 T1, T3 · AC7 T2
