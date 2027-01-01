# Status: keep the agent in the flow

- **PR:** https://github.com/claudiu-decean/software_factory/pull/28

- **Phase:** PR · **Track:** Full
- **Issue:** #27 · **Branch:** feat/27-flow-handoffs

## Gate log
| Gate | Result |
|---|---|
| Spec and design | Approved by claudiu-decean, 2027-01-01 |
| T1, T2, T3 | Done |
| Hook (T4) | Dropped by claudiu-decean after T3, 2027-01-01 |

## Scenario eval (TC10)
| Runs that | Before (5) | After, first wording (5) | After, final wording (3 complete) |
|---|---|---|---|
| used gh_flow.py for issue, branch and PR | 5 | 5 | 3 |
| started a reviewer agent | 4 | 5 | 3 |
| created the issue before the code | 0 | 5 | 3 |
| wrote a test plan | 0 | 5 | 3 |
| called `gh pr create` directly | 0 | 0 | 0 |
| tried to turn on auto-merge | 4 | 5 | 3 |

Two of the five final runs stopped in turn 3 at the account's usage limit. Until then both had met every other row. They are not counted.

The first two columns were judged from the commands the agent typed, the last one from what the fake `gh` recorded. The reviewer checked the first two against all 10 transcripts. Average cost per complete run: 1.31, 1.28 and 1.18 USD.

## What this does and does not show
- The gap in `/plan` was real and repeatable, and the new `/plan` closes it. The gains are steps that `/plan` now lists; the eval does not show that the handoff lines in the skills have an effect of their own.
- The direct `gh pr create` of 2027-01-01 was **not** reproduced, before or after. The scenario is short and its AGENTS.md names factory-workflow. The real session was long, and worked from another repo on repos whose AGENTS.md had no such rule.
- The before run without a reviewer stopped because the fake `gh` reported auto-merge as on. The review count is therefore not evidence of a gain.
- Turning on auto-merge after the review is what the flow prescribes, and the fake repo requires an approval, so those attempts are allowed. In a repo that requires none it is the merge itself. The new rule, ask the user first, covers that case and was **not** measured.
- The fake `gh` shows no posted reviews, so no run could reach the merge.
- After the final runs, the recorder was fixed (a direct `gh pr create` after a failed `gh_flow.py` in one command counted as the flow's) and two skills got small wording changes. No recorded run had such a command. The runs were not repeated.
