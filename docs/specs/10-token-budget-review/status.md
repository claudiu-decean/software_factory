# Status: 10-token-budget-review

- **Issue:** https://github.com/claudiu-decean/software_factory/issues/10
- **Branch:** `feat/2-github-native-feature-flow` (kept by the owner's choice)
- **Track:** Full (GitHub-native), delivered as one PR per user story
- **Current phase:** Build, S1 and S2 done
- **Owner:** claudiu-decean / agent: Claude Code

## Gate log
| Date | Phase | Result | Evidence |
|---|---|---|---|
| 2026-12-30 | Plan | approved by claudiu-decean | "ok" in chat: four PRs, S1 first |
| 2026-12-30 | Build S1 | green | 61/61 tests (9 new); validate 0 errors; listing 15,303 → 7,009 chars |
| 2026-12-30 | Build S2 | green | 70/70 tests (9 new); validate 0 errors; preloads 29 → 15 skills; pytorch body 270 → 200 lines |

## Progress
- [x] S1: AC1.1, AC1.2, AC1.3
- [x] S2: AC2.1–AC2.4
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
- Agents keep `skills` for core preloads (Claude renders them as a YAML
  list) and gain `skills_on_demand`, which every tool's prompt names but
  none preloads. Product analyst, reviewer, and tech writer preload one.
- meta-stack-skill keeps its concrete `gh_flow.py` commands: it runs the
  flow against the factory repo from another project, which the flow skill
  does not describe. The other skills now point to factory-github-flow by
  step number.
- `.github-flow.json` stays indented: it is a committed file, not output
  an agent reads.
