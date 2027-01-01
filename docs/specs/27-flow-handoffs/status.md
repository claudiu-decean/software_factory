# Status: keep the agent in the flow

- **PR:** https://github.com/claudiu-decean/software_factory/pull/28

- **Phase:** PR · **Track:** Full
- **Issue:** #27 · **Branch:** feat/27-flow-handoffs · **PR:** none yet

## Gate log
| Gate | Result |
|---|---|
| Spec and design | Approved by claudiu-decean, 2027-01-01 |
| T1, T2, T3 | Done |
| Hook (T4) | Dropped by claudiu-decean after T3, 2027-01-01 |

## Scenario eval (TC10), 5 runs per side, same fixture
| Runs that | Before | After |
|---|---|---|
| used gh_flow.py for issue, branch and PR | 5 | 5 |
| started a reviewer agent | 4 | 5 |
| created the issue before the code | 0 | 5 |
| wrote a test plan | 0 | 5 |
| called `gh pr create` directly | 0 | 0 |

Average cost per run as reported by the CLI: 1.31 before, 1.28 after (USD).

## What this does and does not show
- The gap in `/plan` was real and repeatable, and the text closes it.
- The direct `gh pr create` of 2027-01-01 was **not** reproduced, before or after. The scenario is short and the repo's AGENTS.md names factory-workflow. The real session was long, and worked from another repo on repos whose AGENTS.md had no such rule.
- The before run without a reviewer stopped because the fake `gh` reports auto-merge as on. The review count is therefore not evidence of a gain.
- The fake `gh` shows no posted reviews, so no run could reach the merge.
- In one after run the agent took "ok" as permission to turn on auto-merge. The build handoff now says that "ok" does not cover the merge. That wording was changed after the runs and was not measured again.
