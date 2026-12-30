# Status: 15-trigger-eval-gate

- **PR:** https://github.com/claudiu-decean/software_factory/pull/16

- **Branch:** `feat/15-trigger-eval-gate`

- **Issue:** https://github.com/claudiu-decean/software_factory/issues/15
- **Track:** Full (GitHub-native)
- **Current phase:** PR #16 open, auto-merge off; next: owner reviews and merges
- **Owner:** claudiu-decean / agent: Claude Code

## Gate log
| Date | Phase | Result | Evidence |
|---|---|---|---|
| 2026-12-30 | Specify | written by the owner | issue #15 |
| 2026-12-30 | Plan | approved by claudiu-decean | "Proceed" in chat (two runs per prompt) |
| 2026-12-30 | Build T1-T8 | green | 112/112 tests; validate 0 errors, 0 warnings; dist up to date; `gh_flow.py status 14` warns |

## Decisions
- 2026-12-30: the owner approved the CLI's default model for CI (not
  `haiku`), and a PR with auto-merge off.
- Not tested: the `trigger-evals` workflow in CI (no `ANTHROPIC_API_KEY`
  secret). The runner was run locally against the real CLI (2.1.352).
- One test was red on the untouched branch when the checkout sits under the
  real home folder (`test_coverage_complete_for_python`); fixed in its own commit.
- Risk: low. Advisory CI, local scripts, and docs; no data, auth, or public
  API. No ADR: every choice is reversible in one commit.
- One PR for all four stories, as the issue is one spec.
- AC4.3's facts were read on the live pages on 2026-12-30 and are confirmed.
  One precision: Claude Code's 1,536-character cap covers `description` and
  `when_to_use` combined.
