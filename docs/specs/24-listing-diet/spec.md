# Spec 0000: listing diet for the factory and the researcher pack

- **Status:** Approved
- **Author:** Claude (/plan) · **Approver:** claudiu-decean · **Date:** 2026-12-31
- **Issue:** https://github.com/claudiu-decean/software_factory/issues/24
- **PR:**

## Problem
Every session loads the names and descriptions of all installed skills, commands and agents. With both packs installed globally that is about 10,000 characters of skill and command listing (factory 5,717 + 11 commands ≈ 950; researcher ≈ 2,650 + 8 commands ≈ 700), above Claude Code's listing budget (1% of the context window, about 8,000 characters on a 200k window), so descriptions are dropped. Agent descriptions add another 3,200 characters to every session (factory 1,999, researcher 1,224). The SkillReducer study of 55,315 public skills found descriptions about half longer than they need to be and over 60% of skill bodies non-actionable. Review #23 also left five small follow-ups.

## Goals
- Both packs installed globally fit Claude Code's listing budget with headroom: combined skills and commands ≤ 7,700 characters.
- Agent descriptions shrink by about half.
- Triggering does not get worse (paired trigger evals).
- The largest skill bodies shrink without losing actionable steps.

## Non-goals
- `disable-model-invocation` (rejected: 4 of 5 candidates are reached by ordinary requests).
- Claude-only frontmatter (`context: fork`, `paths`, `when_to_use`) or `!` command injection in shared skills.
- Changing user settings such as `skillListingBudgetFraction` (documented as an option only).

## Users and stories
### S1: Short, precise skill descriptions
As an agent tool loading the factory, I want each description to say what the skill does and when to use it in one short sentence, so that every skill stays listed and the right one loads.

**Acceptance criteria**
- AC1.1: Given every skill, then its description is at most 140 characters (validator warns above 140 and errors above 200), in third person, with a "Use when" or "Use for" clause.
- AC1.2: Given a description with a "Not for" clause, then the skill is an `owner` or `other` in `evals/overlaps.json`; other skills have no such clause.
- AC1.3: Given the shortened descriptions, when paired trigger evals run against `main` for every changed skill, then the trigger rate drops by no more than 5 points and the false-trigger rate does not rise.

### S2: Short agent and command descriptions
As a session that lists agents and commands, I want their descriptions short, so that they cost little context.

**Acceptance criteria**
- AC2.1: Given every agent, then its description is at most 120 characters: the role and when to delegate to it; the validator errors above 160.
- AC2.2: Given every command, then its description is at most 60 characters; the validator errors above 90.

### S3: Budgets that cover what is really loaded
As a maintainer, I want the checks to measure the listing the tools actually load, so that the budget cannot be exceeded unnoticed.

**Acceptance criteria**
- AC3.1: Given the validator, then it reports and checks the pack's global listing as skills plus commands (non-stack), at most 5,200 characters for the factory.
- AC3.2: Given `install.sh`, then after installing it prints the combined listing of every skill and command in the target folders (all packs, not just this one) and warns above 8,000 characters, naming `install.sh --project` and `skillListingBudgetFraction` as ways out.

### S4: Leaner skill bodies
As an agent that loads a skill, I want its body to hold the steps it acts on, with rarely needed detail in references, so that loaded context stays small.

**Acceptance criteria**
- AC4.1: Given `factory-github-flow` and `factory-workflow`, then each body is at most 900 words; the detail moved out (watching and cleanup, offline and fix tracks, sub-issue mode) is in `references/`, linked from the step that needs it.
- AC4.2: Given the validator, then it warns when a skill body exceeds 900 words.

### S5: Review #23 follow-ups
**Acceptance criteria**
- AC5.1: Given factory-workflow Step 0, then copies reported `modified` are described as "edited, or from an older factory version: send edits to the factory, or delete the copy if unused" (and design 22 says the same).
- AC5.2: Given `check` with only modified copies, then `action` starts with "ask the user", not "none;".
- AC5.3: Given `uninstall.sh` keeping a `.factory-stacks.json`, then the message distinguishes include/exclude settings from an unreadable file, says `--force` does not remove it, and says to run uninstall again after removing it.
- AC5.4: Given TC38, then it also asserts that no copy is reported modified; and the install read-error branch has a test.

## Non-functional requirements
| Area | Requirement |
|---|---|
| Quality | Paired trigger evals: no regression beyond 5 points on changed skills |
| Portability | Same files for all four tools; stdlib only; bash 3.2 |
| Scope | The researcher pack makes the same changes in its own repo and PR (see its docs/specs/1-listing-diet/) |
