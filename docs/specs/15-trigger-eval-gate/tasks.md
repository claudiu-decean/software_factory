# Tasks 15: Trigger-eval regression gate, honest eval runner, and merge-gate warning

Spec: ./spec.md · Design: ./design.md · Test plan: ./test-plan.md
Verify command (all tasks): `python3 scripts/validate.py && python3 scripts/sync.py && python3 -m unittest discover -s tests`

Write the failing tests first in every task. T1 to T5 run in order; T6, T7,
and T8 are independent of them and of each other.

## T1: Probe failures are errors, and stderr never blocks  (covers AC2.1, AC2.3)
- Tests: TC43, TC44, TC47
- [x] Teach `tests/fake_claude.py` to hang, flood stderr, return an error result, and exit early
- [x] Implement in: `scripts/trigger_evals.py` (`run_case`)
- [x] Verify: `python3 -m unittest tests.test_trigger_evals`
- Depends on: none

## T2: Report errors and exit 2 when most probes fail  (covers AC2.1, AC2.2)
- Tests: TC45, TC46
- [x] Implement in: `scripts/trigger_evals.py` (`score`, `table`, `main`); leave errored probes out of the rates
- [x] Verify: `python3 -m unittest tests.test_trigger_evals`
- Depends on: T1

## T3: `--runs N` reports the mean  (covers AC1.2)
- Tests: TC48
- [x] Implement in: `scripts/trigger_evals.py`; one miss entry per prompt, with `hits` and `runs`
- [x] Verify: `python3 -m unittest tests.test_trigger_evals`
- Depends on: T2

## T4: Compare base and PR skills in one interleaved run  (covers AC1.1)
- Tests: TC49, TC50, TC51, TC52
- [x] Implement in: `scripts/trigger_evals.py` (`--compare-skills-dir`, `--tolerance`), porting from `origin/feat/10-token-budget-review`
- [x] Verify: `python3 -m unittest tests.test_trigger_evals`
- Depends on: T3

## T5: Run the comparison in CI  (covers AC1.1, AC1.2)
- Tests: TC53
- [x] Implement in: `.github/workflows/trigger-evals.yml` (base from `HEAD^1`, model and runs variables)
- [x] Document the gate, options, cost, and exit codes in `evals/README.md`; correct the 80% wording in `docs/authoring-guide.md`
- [x] Verify: `python3 -m unittest tests.test_trigger_evals`
- Depends on: T4

## T6 [P]: Warn when nothing requires an approval  (covers AC3.1)
- Tests: TC54, TC55, TC56, TC57
- [ ] Add rules responses and an empty review decision to `tests/fake_gh.py`
- [ ] Implement in: `skills/factory-github-flow/scripts/gh_flow.py` (`approval_gate`, `cmd_pr`, `cmd_status`)
- [ ] Update steps 3 and 5 and the prerequisites in `skills/factory-github-flow/SKILL.md`
- [ ] Verify: `python3 -m unittest tests.test_gh_flow tests.test_gh_flow_worktree`
- Depends on: none

## T7 [P]: Tighter validator rules  (covers AC4.1, AC4.2, AC4.4)
- Tests: TC58, TC59, TC60
- [ ] Implement in: `scripts/validate.py`
- [ ] Add `## Contents` to `skills/stack-python-pytorch/references/testing-patterns.md`
- [ ] State the new limits in `docs/authoring-guide.md`
- [ ] Verify: `python3 scripts/validate.py` reports 0 errors and 0 warnings
- Depends on: none

## T8 [P]: Document listing budgets and competing built-ins  (covers AC4.3, AC4.4)
- Tests: TC61
- [ ] `docs/compatibility.md`: Claude Code's 1% budget and 1,536-character cap (`description` plus `when_to_use`), the settings that change them, and the citation
- [ ] `docs/compatibility.md`: correct "Every tool loads all names and descriptions", which contradicts the Codex names-only entry
- [ ] `evals/README.md`: built-in skills stay visible in probes and compete
- [ ] Verify: `python3 scripts/validate.py`
- Depends on: none

## T9: Verify all ACs end-to-end and update docs  (covers all)
- [ ] Run the full verify command, `python3 scripts/sync.py --check`, and the `pin_actions.py --check` command from AGENTS.md
- [ ] Run `gh_flow.py status` on the new PR and confirm that it warns about 0 approvals
- [ ] If the API key is set, confirm one real `trigger-evals` CI run; otherwise record in `status.md` that it is untested
- [ ] Mark the test plan green, tick the issue's criteria, and commit `dist/` with the sources
- Depends on: T1 to T8
