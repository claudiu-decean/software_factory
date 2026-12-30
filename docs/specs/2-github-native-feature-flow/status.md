# Status: 0001 GitHub-native feature flow

- **PR:** https://github.com/claudiu-decean/software_factory/pull/3

- **Branch:** `feat/2-github-native-feature-flow`

- **Issue:** https://github.com/claudiu-decean/software_factory/issues/2

- **Track:** Full (GitHub-native)
- **Current phase:** Merged (PR #3, f2efbbd)
- **Owner:** claudiu-decean / agent: Claude Code
- **Spec:** ./spec.md · **Test plan:** ./test-plan.md · **Tasks:** ./tasks.md

## Gate log
| Date | Phase | Result | Evidence |
|---|---|---|---|
| 2026-12-30 | Specify | approved by claudiu-decean | plan approved in chat |
| 2026-12-30 | Issue | created #2 (checklist mode) | gh_flow.py issue |
| 2026-12-30 | Branch | feat/2-github-native-feature-flow linked to #2 | gh issue develop |
| 2026-12-30 | Build | green | validate.py 0 errors; sync --check up to date; 12/12 unit tests pass; actions pinned |
| 2026-12-30 | Self-verify | pass | gh invoked with argv lists (no shell); bodies via temp files, deleted; no token handling; `review` refuses approve |

| 2026-12-30 | PR | #3 opened (auto-merge off until human approval) | gh_flow.py pr |
| 2026-12-30 | PR review | 1 Major + 1 Minor posted on #3; both fixed with tests (TC16–TC18) | gh_flow.py review |

## Decisions
- 2026-12-30: Solo repo, so the ruleset requires the `validate` check and 0 approvals; the human approves in chat before auto-merge is enabled.

## Open questions / risks
- None
