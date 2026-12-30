# Status: 10-token-budget-review

- **Issue:** https://github.com/claudiu-decean/software_factory/issues/10
- **Branch:** `feat/2-github-native-feature-flow` (kept by the owner's choice)
- **Track:** Full (GitHub-native), delivered as one PR per user story
- **Current phase:** Build, S1 done
- **Owner:** claudiu-decean / agent: Claude Code

## Gate log
| Date | Phase | Result | Evidence |
|---|---|---|---|
| 2026-12-30 | Plan | approved by claudiu-decean | "ok" in chat: four PRs, S1 first |
| 2026-12-30 | Build S1 | green | 61/61 tests (9 new); validate 0 errors; listing 15,303 → 7,009 chars |

## Progress
- [x] S1: AC1.1, AC1.2, AC1.3
- [ ] S2: AC2.1–AC2.4
- [ ] S3: AC3.1–AC3.4
- [ ] S4: AC4.1–AC4.3

## Decisions
- The review's overlap list was not committed, so the 15 overlapping triggers
  are recorded in `evals/overlaps.json`. S4 reuses them as near-miss
  negatives.
- A skill "claims" a phrase when it appears before its closing "Not for"
  clause. Hyphenated skill names do not count as a mention.
- "Use when" or "Use for" is now required. "Use before/after/during" no
  longer passes, so every skill starts its trigger clause the same way.
- The spec lives in `docs/specs/10-token-budget-review/` (issue-number
  convention); the issue's link to `0008-token-budget-review` is stale.
