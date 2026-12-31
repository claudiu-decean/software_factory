# Authoring guide: writing good factory skills

These rules combine the guidance from Anthropic (Agent Skills, Claude Code
best practices), OpenAI (Codex AGENTS.md and skills), GitHub (Copilot custom
agents and skills), Google (Gemini CLI), and community practice (GitHub
Spec Kit, Conventional Commits, ADRs). `scripts/validate.py` enforces the
mechanical rules.

## 1. Portability first
- Use only the open-spec frontmatter fields: `name`, `description`,
  `license`, `metadata` (plus `compatibility` and `allowed-tools` if they are
  ever needed). Put custom data under `metadata`. Every `metadata` value is
  a string: write lists as `a, b`, and quote dates, numbers, and booleans
  (`verified: "2026-12-30"`), or YAML parsers read them as other types. Quote
  any value that contains `: `.
- Never put tool-specific syntax in canonical files. `scripts/sync.py`
  translates agents and commands.
- Never hardcode stack commands. Refer to `AGENTS.md` or `make <target>`.
  The new-project templates guarantee that the uniform targets
  `setup lint format typecheck test build audit` exist.
- Paths to bundled scripts and templates are relative to the skill folder
  (`scripts/x.py`, `../other-skill/scripts/x.py`). Paths into the factory
  checkout start with `<factory_root>/` or `<worktree>/`. The validator
  checks that every script path resolves.
- Every step must run unattended: no `$EDITOR`, pagers, or prompts. Have the
  agent write files with its own tools.

## 2. Descriptions decide triggering
The agent sees only `name` and `description` until it loads the skill.
- Third person. Say *what* the skill does in one clause, then *when* to use
  it ("Use when ..." or "Use for ..."), with concrete trigger words users
  actually type. Leave content lists to the body.
- Aim for 140 characters or less; the validator warns above 140 and fails
  above 200 (agents: 120/160, commands: 60/90). No `<` or `>`. Every tool
  lists all descriptions in every session, next to other packs, so a global
  install's skills and commands stay within 5,200 characters (Claude Code
  drops descriptions past its ~8,000 budget; Codex falls back to names
  only). Short descriptions route as well as long ones: keep the words the
  eval prompts use, and check with paired trigger evals.
- Keep a "Not for" clause only for pairs in `evals/overlaps.json`; anywhere
  else it costs listing space for nothing.
- Bodies: aim for 900 words or less (warning above); move rarely needed
  detail into `references/`, linked from the step that needs it.
- One owner per trigger. When two skills could claim a phrase, record it in
  `evals/overlaps.json`; only the owner uses it, and the other description
  ends with "Not for ... (use owner)". The validator enforces all of this.
- If a skill does not trigger in evals, fix the description before anything
  else.

## 3. Progressive disclosure, concise bodies
- `SKILL.md` stays under 500 lines (most are 60–150). The agent is smart:
  write only what it would not otherwise know (order, gates, conventions,
  sharp edges).
- Put long checklists and reference material in `references/` and link them
  from the step that needs them. Links go only one level deep. A reference
  over 100 lines needs a `## Contents` section.
- A procedure lives in one skill. Other skills point to it in one line
  ("Open the PR with **factory-github-flow** (step 3)") rather than
  restating it, so copies cannot drift.
- Agent roles preload at most 2 core skills (`skills`). List the rest in
  `skills_on_demand`, which the role prompt names but does not load.
- Put output skeletons in `templates/`, and deterministic or fragile
  operations in `scripts/` (stdlib Python or POSIX shell, with clear errors
  and a `--dry-run` where they write).

## 4. Shape of a skill
`When to use / when not` → `Procedure` (numbered, imperative) → `Rules` →
`Definition of done` (a checklist the agent verifies). Name the next skill in
`metadata.next` so `factory-workflow` can chain phases.

## 5. Safety and honesty built in
- Human approval gates for specs, risky designs, production actions,
  destructive DB steps, pushes and merges, and creating GitHub repos.
- Read-only by default for reviewers, auditors, and incident diagnosis.
- "Never weaken tests or disable rules to go green." "Report failures
  plainly." Every skill's definition of done asks for evidence that the
  checks actually ran.
- Least privilege everywhere: agent tool lists, and CI `permissions:`.

## 6. Context engineering
- Persist state to files (`docs/specs/<id>/status.md`) rather than relying on
  the conversation.
- Explore, then plan, then implement, then verify, then commit. Keep PRs
  small.
- Delegate to narrow subagents for parallel or noisy work (searching,
  reviewing). Summarize their results back.

## 7. Stack skills
- Two levels only: `stack-<lang>` (it matches the scaffold pack name) and
  `stack-<lang>-<framework>`. Use `metadata.phase: stack`.
- Required metadata: `stack` (plus `framework`), `sources` (official https
  docs, release notes), and `verified` (YYYY-MM-DD). The validator rejects
  a skill without them.
- Fixed sections, so agents know where to look:
  - **Language:** Toolchain · Project layout · Lint, format, and types ·
    Unit tests · Integration tests · Security · Dependencies · Packaging,
    Docker, and CI · Observability · Common mistakes · Definition of done.
  - **Framework:** When to use / when not · topic sections · Testing ·
    Security · Common mistakes · Definition of done.
- Open with one line, "Scaffold baseline (verified DATE): …". Keep
  time-sensitive detail out of the body; CI's `stacks` job verifies the pins.
- Every scaffold pack must have a language skill (validator-enforced). New
  gaps are filled with **meta-stack-skill**; start from
  `skills/meta-stack-skill/templates/stack-skill.md`.

## 8. Evals
Every skill has `evals/<name>.json` ([format](../evals/README.md)): at least
three should-trigger prompts, should-not-trigger prompts that include a
**near miss** (a prompt another skill owns, named in `expect`), and an
expected-behavior checklist. When you change a skill, run
`python3 scripts/trigger_evals.py --skills <name>` (Claude Code, ≥ 80% trigger
rate) and check at least one other tool by hand. CI compares the PR with its
base instead and fails on a regression ([evals/README.md](../evals/README.md)).
