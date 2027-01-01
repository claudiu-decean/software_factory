# Status: start in a worktree before the first file

- **Track:** Light (design: follows the existing worktree support of #4)
- **Current phase:** PR
- **Issue:** https://github.com/claudiu-decean/software_factory/issues/29
- **Branch:** `fix/29-worktree-first`
- **Worktree:** `../software_factory.worktrees/worktree-first`
- **PR:** https://github.com/claudiu-decean/software_factory/pull/30

## Gate log
| Date | Phase | Result | Evidence |
|---|---|---|---|
| 2027-01-01 | Specify | approved by claudiu-decean | in-session approval of the change, before this spec was written down |
| 2027-01-01 | Build | green | validator 0 errors, `dist/` up to date, 206 tests passed (230 after the reviews and the merge of `main`) |
| 2027-01-01 | PR review | changes requested, fixed | 2 Major, 4 Minor, 2 Nit by a separate reviewer agent on `bea473c` |
| 2027-01-01 | PR review | changes requested, fixed | Second review, on `d488a9b`: `main` had moved, and its new `/plan` created the issue before the worktree rule |

## Open questions / risks
- It is not measured whether agents follow the text (TC5).
- Follow-up (#31): `meta-stack-skill` still writes its spec in the main factory checkout and then moves it with `branch --worktree`.
- Follow-up (#31): `build-debugging` and `build-implement-tdd` can also be the first skill that writes, and do not point to the rule.
