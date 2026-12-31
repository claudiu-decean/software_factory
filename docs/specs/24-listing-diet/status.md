# Status: 24 listing diet for the factory and the researcher pack

- **Track:** Full
- **Current phase:** PR
- **Owner:** claudiu-decean / agent: Claude Code
- **Spec:** ./spec.md · **Design:** ./design.md · **Test plan:** ./test-plan.md · **Tasks:** ./tasks.md
- **Issue:** https://github.com/claudiu-decean/software_factory/issues/24
- **Branch:** `feat/24-listing-diet`
- **PR:** https://github.com/claudiu-decean/software_factory/pull/25
- **Sister change:** researcher `docs/specs/1-listing-diet/`

## Gate log
| Date | Phase | Result | Evidence |
|---|---|---|---|
| 2026-12-31 | Specify | approved by claudiu-decean | chat |
| 2026-12-31 | Design | draft; not risky (text and check changes, reverted with the PR) | design.md |
| 2026-12-31 | Design | approved with the spec (not risky) | chat |
| 2026-12-31 | Plan | 9 tasks, 13 test cases | tasks.md, test-plan.md |
| 2026-12-31 | Build | T1-T9 done; validator 0 errors (7 warnings: stack bodies > 900 words); sync up to date; 200 tests OK on 3.9 and current Python | local run |
| 2026-12-31 | Trigger gate | paired vs main, 2 runs, 34 skills: part 1 (16 skills) trigger 91.7% vs 91.7%, false 0 vs 0; part 2 (18 skills, rerun after a usage-limit stop) 78.2% vs 76.4%, false 0 vs 0, no errors, no skill lost hits. meta-stack-skill fixed after a drop (now 6/9 vs 4/9 on main, 3 runs) | trigger_evals.py --json |
| 2026-12-31 | Review 1 | approve with nits (0 Blocker, 0 Major, 5 Minor); fixed Minor 1-5 and nits 6-9; focused paired eval: factory-github-flow 8/8 vs 8/8, verify-code-review 6/8 vs 4/8, false 0 | PR #25 comment |
| 2026-12-31 | Listing | global 6,621 -> 4,677 (skills + commands); agents 2,098 -> 1,047; both packs installed: 7,105 (target 7,700) | validate.py, install.sh in temp HOME |

## Decisions
- 2026-12-31: Option A (trim and measure, portable) over Claude-only fields, auto-compression, or raising the user's budget.
- 2026-12-31: Trigger gate with 2 runs, not 3 (cost); first run stopped at a usage limit and the missing 18 skills were rerun.
- 2026-12-31: Baseline: factory skills 5,717 + commands ~950; researcher ~2,650 + ~700; agents 3,223 across both.

## Open questions / risks
- Shorter descriptions may lower trigger rates; gated by paired trigger evals.

## Follow-ups (out of scope)
- verify-testing-strategy keeps a flaky-test prompt in should_trigger while 'flaky' belongs to build-debugging (pre-existing).
- installed_listing counts a skill and a command with the same name twice (no collisions today).
- Stack skill bodies are 912-1,162 words (validator warns above 900); trim in a later change.
- gh_flow.py issue keeps only the first line of a wrapped acceptance criterion.
- Claude-only adapters in dist/ (e.g. `!` injection of `ledger.py status` into `/research`, `context: fork` for review agents).
