# Tasks 0000: listing diet

Spec: ./spec.md · Design: ./design.md
Verify command (all tasks): `python3 scripts/validate.py && python3 scripts/sync.py --check && python3 -m unittest discover -s tests`
Test cases: ./test-plan.md (T1: TC1-2, T2: TC3-6, T3-T4: TC7, T5: TC8, T6: TC10, T7: TC9, T8: TC11-13).

Order: measurement and checks first (they show progress), then the rewrites the checks drive, then the trigger-eval gate, and last the follow-ups.

## T1: Budgets count what is loaded  (covers AC3.1)
- [x] Failing tests: listing totals include commands; global ≤ 5,200; worst project ≤ 8,000; agents total reported
- [x] Implement in: `scripts/validate.py`, `scripts/factory_lib.py` (`installed_listing`)
- [x] Verify: the validator prints the new totals; it fails now (global ≈ 6,670) until T3
- Depends on: none

## T2: Limits for descriptions and bodies  (covers AC1.1, AC1.2, AC2.1, AC2.2, AC4.2)
- [x] Failing tests: skill description warn > 140 and error > 200; agent warn > 120 and error > 160; command warn > 60 and error > 90; "Not for" only for overlap skills; body warning > 900 words
- [x] Implement in: `scripts/validate.py`, `tests/test_listing_budget.py`
- Depends on: T1

## T3: Rewrite skill descriptions  (covers AC1.1, AC1.2)
- [x] Rewrite all 34 descriptions to ≤ 140 characters, using each skill's eval prompts for the trigger words; keep "Not for" only for overlap pairs
- [x] Verify: validator 0 errors and 0 description warnings; global listing ≤ 5,200 together with T4
- Depends on: T2

## T4 [P]: Rewrite agent and command descriptions  (covers AC2.1, AC2.2)
- [x] 9 agents ≤ 120 characters (role plus when to delegate); 11 commands ≤ 60 characters
- [x] `python3 scripts/sync.py` regenerates dist/
- Depends on: T2

## T5: Trigger-eval gate  (covers AC1.3)
- [x] `python3 scripts/trigger_evals.py --compare-skills-dir <main checkout>/skills --runs 2` for every skill changed in T3 (2 runs, the script's paired mode, to bound cost)
- [x] Any skill that drops more than 5 points gets words back from its failing prompts; rerun
- [x] Record before and after rates in status.md
- Depends on: T3, T4

## T6 [P]: Leaner bodies for factory-github-flow and factory-workflow  (covers AC4.1)
- [x] Failing test: both bodies ≤ 900 words; moved sections exist in references and are linked from their step
- [x] Move: github-flow watch, cleanup and prerequisites → `references/after-the-pr.md`, `references/prerequisites.md`; workflow tracks and state tree → `references/tracks.md`, `references/state-on-disk.md`
- [x] Verify: link check green; existing content tests (test_review_simplicity, test_stack_tailor SkillTextTest) still green
- Depends on: T2

## T7 [P]: Installer reports the combined listing  (covers AC3.2)
- [x] Failing integration test: temp `$HOME` with a fake second pack; install prints the combined total, and warns above 8,000
- [x] Implement in: `scripts/install.sh` (calls `factory_lib.installed_listing`; prints `listing: unknown` on error)
- Depends on: T1

## T8 [P]: Review #23 follow-ups  (covers AC5.1–AC5.4)
- [x] factory-workflow Step 0 wording and design 22 wording for modified copies
- [x] `stack_tailor.py` action text starts with "ask the user" when only modified copies exist
- [x] `uninstall.sh` keep messages (settings vs unreadable, `--force` note, run uninstall again)
- [x] TC38 asserts `modified == []`; a test for the install manifest-read error branch
- Depends on: none

## T9: Verify all ACs end-to-end and update docs
- [x] Full verify suite; paired trigger evals recorded (T5)
- [x] Install both packs into a temp `$HOME`: combined listing ≤ 7,700 printed by both installers
- [x] README (factory): listing budget section with the measured numbers and the `skillListingBudgetFraction` option; `docs/compatibility.md` numbers
- [x] status.md gate log with before and after numbers
- Depends on: T1–T8
