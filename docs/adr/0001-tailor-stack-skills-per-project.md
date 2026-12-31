# ADR-0001: Tailor stack skills to each project instead of installing them globally

- **Status:** Accepted
- **Date:** 2026-12-31
- **Deciders:** claudiu-decean

## Context
All 7 `stack-*` skills are installed globally, so every session in every repo
lists them (1,381 characters), although a repo uses one or two. With a second
skill pack installed, the listing exceeds Claude Code's ~8,000-character budget
and descriptions are dropped. A repo's stack also changes over time, and
nothing keeps its stack skills in line with it.

## Decision
We will leave `stack-*` skills out of the global install and copy only the ones
a repo needs into that repo, using `stack_tailor.py` (owned by
factory-bootstrap) and a detection table (`stack-markers.json`, owned by
meta-stack-skill). The repo records what was copied in `.factory-stacks.json`.
Agents run `stack_tailor.py check` at the start of every factory-workflow task,
and whenever a change adds or removes a language, framework or dependency
manifest, then `apply` to add missing and remove unneeded skills.

## Consequences
- Positive: global listing drops by about 1,380 characters; each repo lists
  only its stacks; teammates and cloud sessions get them through git; drift is
  detected by a script, not by memory.
- Negative / trade-offs: each repo carries copies that can go stale (reported
  by `check`, refreshed by `apply`); a session outside any repo has no stack
  skills; upgrading users lose global stack links until a repo is tailored.
- Follow-ups: shorten the remaining descriptions (separate change); consider
  extending tailoring to other optional skill groups if they grow.

## Alternatives considered
- One `stack-practices` router skill with per-stack references: rejected
  because it loses per-stack triggering and reshapes the validator and
  meta-stack-skill for a smaller gain in repos that use one stack.
- `install.sh --project --stacks <list>`: rejected because nothing detects a
  stack change, so missing and unneeded skills go unnoticed.
- `paths:` globs on stack skills: rejected because Claude Code's docs do not say
  it removes a skill from the listing, and other tools do not support it.
