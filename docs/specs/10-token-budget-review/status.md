# Status: 10-token-budget-review

- **Issue:** https://github.com/claudiu-decean/software_factory/issues/10
- **Branch:** `feat/2-github-native-feature-flow` (kept by the owner's choice)
- **Track:** Full (GitHub-native), delivered as one PR per user story
- **Current phase:** Build done (S1–S4); next: PR
- **Owner:** claudiu-decean / agent: Claude Code

## Gate log
| Date | Phase | Result | Evidence |
|---|---|---|---|
| 2026-12-30 | Plan | approved by claudiu-decean | "ok" in chat: four PRs, S1 first |
| 2026-12-30 | Build S1 | green | 61/61 tests (9 new); validate 0 errors; listing 15,303 → 7,009 chars |
| 2026-12-30 | Build S2 | green | 70/70 tests (9 new); validate 0 errors; preloads 29 → 15 skills; pytorch body 270 → 200 lines |
| 2026-12-30 | Build S3 | green | 83/83 tests (13 new); validate 0 errors; 95 metadata lists → strings |
| 2026-12-30 | Build S4 | green | 94/94 tests (11 new); validate 0 errors; 178 eval cases; real `claude -p` smoke run on build-debugging: 100% trigger, 0% false, near misses routed to their owners |

## Progress
- [x] S1: AC1.1, AC1.2, AC1.3
- [x] S2: AC2.1–AC2.4
- [x] S3: AC3.1–AC3.4
- [x] S4: AC4.1–AC4.3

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
- Paths into the factory checkout use `<factory_root>/`, `<worktree>/`, or
  `<skills-dir>/`; the validator resolves them against the factory itself.
  Bare script names in prose (`gh_flow.py status`) are references, not paths,
  and are not checked.
- A real YAML parser (Ruby's) showed that unquoted `verified: 2026-12-30`
  loads as a date. Dates are now quoted, and the validator rejects unquoted
  dates, numbers, and booleans in `metadata`.
- Codex behavior is cited from its current skills page (redirected from
  developers.openai.com/codex/skills to learn.chatgpt.com/docs/build-skills).
- Evals moved from Markdown to JSON (`evals/<skill>.json`); `evals/README.md`
  documents the format. Every skill has a near miss whose `expect` names the
  owner; each overlap pair is tested from both sides (validator-enforced).
  The old far-miss prompts stay, with `expect: null`.
- `trigger_evals.py` reads which skill the `Skill` tool loads from
  `claude -p --output-format stream-json`, in a throwaway project holding
  only the factory skills, with `--setting-sources project` and shell, edit,
  and web tools disallowed. It stops a run at the first skill (or after 4
  other tool calls), so a probe costs about one model turn.
- The `trigger-evals` workflow is separate from `validate` and is not added
  to the ruleset. A `secret` job reports whether `ANTHROPIC_API_KEY` is set;
  without it the eval job is skipped. Claude Code is pinned (2.1.358) and
  installed under `$RUNNER_TEMP`. `vars.TRIGGER_EVAL_MODEL` can pick a
  cheaper model.
- Not measured yet: the full 178-case run. Expect roughly 178 short model
  calls per run.
