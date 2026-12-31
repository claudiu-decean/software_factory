# Design 0000: listing diet for the factory and the researcher pack

- **Spec:** ./spec.md · **Status:** Approved · **Date:** 2026-12-31

## Context
Measured on 2026-12-31 (names plus descriptions, as `validate.py` counts them):

| What, loaded every session | Factory | Researcher | Both |
|---|---|---|---|
| Skills (global, non-stack) | 5,717 (27 skills, avg 188 chars) | ~2,650 (13, avg 180) | ~8,370 |
| Commands | ~950 (11) | ~700 (8) | ~1,650 |
| **Skill listing total** | ~6,670 | ~3,350 | **~10,000** |
| Agent descriptions | 1,999 (9) | 1,224 (7) | 3,223 |
| Largest skill bodies | github-flow 1,287 words, workflow 1,180 | research-workflow 694 | |

Claude Code's skill listing budget is 1% of the context window (about 8,000 characters on a 200k window). On overflow it drops the descriptions of the least-used skills, and names always stay. Commands share this listing, so a check that counts only skills misses about 1,650 characters.

### Community and vendor guidance (checked 2026-12-31)
| Source | Guidance used here |
|---|---|
| [Anthropic, skill authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices) | Descriptions in third person, saying what the skill does and when to use it, with trigger terms. Challenge every paragraph the model already knows. SKILL.md works as a table of contents. References one level deep, with a table of contents above 100 lines. Run scripts rather than reading them. Give one default, not a menu. |
| [Claude Code skills docs](https://code.claude.com/docs/en/skills) | Listing budget 1% of the window. Description plus `when_to_use` capped at 1,536 characters. After compaction, the first 5,000 tokens of recent skills are re-attached, so core rules go first. Claude-only fields exist (`context: fork`, `paths`, `when_to_use`, `!` command injection). |
| [SkillReducer (arXiv 2603.29919)](https://arxiv.org/abs/2603.29919) | Across 55,315 skills: 48% description compression and 39% body compression, with +2.8% task quality. Over 60% of body content is non-actionable. Move it to on-demand files, guarded by evals. |
| [Microsoft, "Stop skillmaxxing"](https://developer.microsoft.com/blog/stop-skillmaxxing-save-your-tokens/) | Every installed skill costs context at session start. Keep the set small and scoped. Turn manual-only instructions into prompts. |
| [Anthropic, effective context engineering](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) | Aim for the smallest set of high-signal tokens. Tools return compact output. Subagents explore and return 1,000–2,000-token summaries. Load context just in time. |
| [OpenAI Codex skills](https://developers.openai.com/codex/skills) | Codex lists name, description and path, and reads SKILL.md only when it picks a skill. The same short-description rule applies. |

## Options considered
| Option | Summary | Pros | Cons | Risk | Effort |
|---|---|---|---|---|---|
| A | **Trim text and measure what is loaded**: descriptions ≤ 140, agents ≤ 120, commands ≤ 60; count commands in the budget; installer reports the combined listing; move rarely used body sections to references | Portable to all 4 tools; reversible; measured by trigger evals | Manual rewriting; triggering could regress (gated by evals) | Low | M |
| B | Option A plus Claude-only features in shared skills (`context: fork` on review and survey skills, `!` injection of state, `paths`) | Fewer tool round trips in Claude Code | Other tools read the literal text or reject unknown fields; the factory validator rejects them | Medium | M |
| C | Automatic compression (a SkillReducer-style script that rewrites descriptions) | Scales | New tooling and dependencies; outputs still need review | Medium | L |
| D | Raise the budget for the user (`skillListingBudgetFraction: 0.02`) | One line | Costs context in every session; does not help Codex or Copilot; changes user settings | Low | S |

**Decision:** A. It is the only option that helps every tool, needs no new dependencies, and can be verified (trigger evals, budget checks). B is deferred: a later change could add Claude-only variants in `dist/` (sync.py already renders per tool), for example injecting `ledger.py status` into the Claude `/research` command. D is documented in the README and in the installer warning as a user choice.

## Changes
### Descriptions (both repos)
- Format: `<What it does, in ≤ 1 clause>. Use when/for <2–3 trigger phrases>.` A "Not for … (use X)" clause only for skills listed in `evals/overlaps.json`.
- Validator: `WARN_DESC = 140`, `MAX_DESC_SOFT = 200` (error) for skills. Agents: warn 120, error 160. Commands: warn 60, error 90. The current hard limit of 500 stays as the spec limit.
- Rewrite descriptions with the trigger-eval prompts in hand: keep the words those prompts use.

### Budget checks
- `listing_totals()` gains commands: `global = non-stack skills + commands`, and `worst_project = global + all stack skills`. Factory max is 5,200 for global, 8,000 for worst project. The researcher validator checks its pack at ≤ 2,600.
- `install.sh` (both repos) ends with one line: `listing: N chars of skill and command descriptions installed in <dir> (all packs; budget ~8,000)`. Above 8,000 it adds a warning naming `--project` and `skillListingBudgetFraction`. Measurement is a short stdlib Python snippet that reads each `SKILL.md` and command front matter in the target folders, symlinks included. In each repo it is a shared function in `scripts/<lib>.py`, so the validator and the installer count the same way.

### Bodies (factory)
- `factory-github-flow`: move "5. Watch until merged" and "6. Clean up" detail and the prerequisites list into `references/after-the-pr.md` and `references/prerequisites.md`. SKILL.md keeps one line per step, plus the commands and the rules.
- `factory-workflow`: move the Fix, Light and Offline track paragraphs and the "State on disk" tree into `references/tracks.md` and `references/state-on-disk.md`. The routing table, the phase table and the operating rules stay at the top (compaction keeps the first 5,000 tokens).
- Validator: warn when a body exceeds 900 words.

### Review #23 follow-ups
See spec S5. These are text, test and message changes in `factory-workflow`, `stack_tailor.py` `action_text`, `uninstall.sh`, the tests, and design 22.

## Interfaces
- `validate.py`: `listing_totals(skill_descs, command_descs)` returns `{"global", "worst_project"}`. There are new limit constants, and `body_warnings(name, body)`.
- `scripts/factory_lib.py`: `installed_listing(base: Path) -> int` (also used by `install.sh` through `python3 -c`).
- No change to skill names, folders, commands or script CLIs.

## Error handling and edge cases
- A description that fails its trigger evals after trimming keeps the extra words that the failing prompt needs. The evals decide, not the character count.
- The installer count must not fail the install: on any error it prints `listing: unknown` and continues.

## Security
No new inputs, no network, no new dependencies. The installer snippet only reads front matter.

## Observability
The validator prints `listing: global N (skills S + commands C), worst project W`, plus the agent total. The installer prints the combined installed listing. Paired trigger-eval reports go into status.md.

## Test approach
| Acceptance criterion | Test level | Notes |
|---|---|---|
| AC1.1, AC1.2, AC2.1, AC2.2, AC4.2 | unit | validator limit tests (pattern in tests/test_listing_budget.py) plus a repo-wide check |
| AC1.3 | integration | `trigger_evals.py --compare-skills-dir <main>/skills` for every changed skill, 3 runs |
| AC3.1 | unit | totals include commands; oversized fake fails |
| AC3.2 | integration | install into a temp `$HOME` that already has another pack's skills; output names the combined total; warning above 8,000 |
| AC4.1 | unit | word count of the two bodies; links to the new references resolve (existing link check) |
| AC5.1–AC5.4 | unit / integration | content checks and stack_tailor and uninstall tests |

## Rollout and rollback
One factory PR and one researcher PR. Both are text and check changes, rolled back by reverting the PR. Users pick them up with `git pull` (global installs are symlinks).

## Risks and open questions
- Shorter descriptions could trigger less often. This is gated by paired evals (AC1.3), and any skill that regresses gets words back.
- The 1% budget is measured in the model's context window, so it is larger on 1M-token models. 8,000 characters is the conservative 200k figure.
- Other installed packs (plugins and built-in skills) also use the budget. The installer count shows the real total, but this change cannot control it.
