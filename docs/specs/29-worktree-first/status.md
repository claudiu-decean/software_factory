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
| 2027-01-01 | Build | green | validator 0 errors, `dist/` up to date, 206 tests passed |

## Open questions / risks
- It is not measured whether agents follow the text (TC5).
