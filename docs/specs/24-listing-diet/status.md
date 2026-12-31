# Status: 0000 listing diet for the factory and the researcher pack

- **Track:** Full
- **Current phase:** Issue
- **Owner:** claudiu-decean / agent: Claude Code
- **Spec:** ./spec.md · **Design:** ./design.md · **Test plan:** ./test-plan.md · **Tasks:** ./tasks.md
- **Issue:** https://github.com/claudiu-decean/software_factory/issues/24
- **Branch:** `feat/24-listing-diet`
- **PR:**
- **Sister change:** researcher `docs/specs/1-listing-diet/`

## Gate log
| Date | Phase | Result | Evidence |
|---|---|---|---|
| 2026-12-31 | Specify | approved by claudiu-decean | chat |
| 2026-12-31 | Design | draft; not risky (text and check changes, reverted with the PR) | design.md |
| 2026-12-31 | Plan | draft, 9 tasks | tasks.md |

## Decisions
- 2026-12-31: Option A (trim and measure, portable) over Claude-only fields, auto-compression, or raising the user's budget.
- 2026-12-31: Baseline: factory skills 5,717 + commands ~950; researcher ~2,650 + ~700; agents 3,223 across both.

## Open questions / risks
- Shorter descriptions may lower trigger rates; gated by paired trigger evals.

## Follow-ups (out of scope)
- Claude-only adapters in dist/ (e.g. `!` injection of `ledger.py status` into `/research`, `context: fork` for review agents).
