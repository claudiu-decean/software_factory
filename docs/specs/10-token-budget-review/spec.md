# Spec 0008: Token budget and quality recommendations from the independent review

- **Status:** Approved
- **Author:** Claude (factory-workflow) · **Approver:** claudiu-decean · **Date:** 2026-12-30
- **Issue:** https://github.com/claudiu-decean/software_factory/issues/10
- **PR:** <link>

## Problem
An independent review measured these problems:
- The always-loaded skill listing is about 3,960 tokens: 34 descriptions,
  15.8k chars, 62% of them content lists. That is about 2× Claude Code's
  listing budget, so descriptions are already being dropped, and about 2×
  Codex's 8k-char fallback.
- Agent roles preload 0.9–5.8k tokens of skill bodies per spawn.
- The GitHub-flow procedure is restated in 4 or more skills, and the copies
  have drifted.
- Script paths are inconsistent, and there is an `$EDITOR` step that agents
  cannot run.
- Metadata values are lists, but the spec requires strings.
- Evals are prose, with only far-miss negatives and no automation.

## Goals
- Halve the always-loaded cost, and keep it down with validator budgets.
- Each trigger phrase has one owning skill.
- Leaner agents, one source of truth for the flow, and resolvable script
  paths.
- Trigger evals that are measurable locally and in CI.

## Non-goals
- R15 (removing meta-skill-authoring from the global install): it saves
  about 130 tokens but adds an installer special case.

## Users and stories
### S1: Small, precise listing
As an agent tool loading the factory, I want short trigger-focused descriptions, so that every skill stays listed and the right one loads.

**Acceptance criteria**
- AC1.1: Given all skills, then the total name-plus-description listing is ≤ 8,000 chars, every description is ≤ 500 chars and contains "Use when" or "Use for", and none contains `<` or `>`.
- AC1.2: Given the validator, then it enforces these budgets:
  - Description: warning at 350 chars, error at 500 (stack skills: warning at 250).
  - Listing: warning at 8,000 chars.
  - Body: warning at 300 lines.
  - References over 100 lines must have a table of contents.
  - Agents preload at most 2 skills.
- AC1.3: Given each overlapping trigger phrase from the review, then exactly one skill claims it, and the other says "Not for … (use X)".

### S2: Less context per task
As an agent running a task, I want only the instructions I need, so that context is spent on the work.

**Acceptance criteria**
- AC2.1: Given the agent roles, then each preloads at most 2 core skills, and the rest are listed to load on demand. Claude agents render `skills:` as a YAML list.
- AC2.2: Given the GitHub-flow procedure, then only factory-github-flow describes it in full, and the other skills point to it in one line. The worktree and solo-repo details live in its `references/`.
- AC2.3: Given stack-python-pytorch, then the distributed, serving, export, and performance detail is in `references/`, and the body is ≤ 200 lines.
- AC2.4: Given script output from `gh_flow.py` and `stack_coverage.py`, then it is compact JSON.

### S3: Correct and portable
As a user of any tool, I want instructions that run as written, so that agents don't waste turns searching or fail.

**Acceptance criteria**
- AC3.1: Given any script path mentioned in a SKILL.md, then it is relative to that skill's folder (or `../<skill>/…`) and resolves. The validator checks this.
- AC3.2: Given meta-stack-skill, then no step needs an interactive editor.
- AC3.3: Given skill frontmatter, then every `metadata` value is a string, and the tools reading it still work.
- AC3.4: Given the docs, then `compatibility.md` reflects the Codex names-only listing and Copilot's duplicate behavior. The AGENTS.md templates name the factory-workflow and stack skills.

### S4: Measurable triggering
As the factory maintainer, I want automated trigger evals, so that description changes are measured, not guessed.

**Acceptance criteria**
- AC4.1: Given `evals/<skill>.json` for every skill, then it has should-trigger prompts and near-miss should-not-trigger prompts (drawn from the overlap pairs).
- AC4.2: Given `scripts/trigger_evals.py`, when it runs locally, then it reports the per-skill and overall should-trigger and false-trigger rates, using `claude -p`.
- AC4.3: Given a PR touching `skills/` or `evals/` and an `ANTHROPIC_API_KEY` secret, then a non-required `trigger-evals` CI job runs it and fails below an 80% should-trigger rate. Without the secret, the job is skipped.
