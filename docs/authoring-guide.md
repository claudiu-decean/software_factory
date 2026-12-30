# Authoring guide: writing good factory skills

These rules combine the guidance from Anthropic (Agent Skills, Claude Code
best practices), OpenAI (Codex AGENTS.md and skills), GitHub (Copilot custom
agents and skills), Google (Gemini CLI), and community practice (GitHub
Spec Kit, Conventional Commits, ADRs). `scripts/validate.py` enforces the
mechanical rules.

## 1. Portability first
- Use only the open-spec frontmatter fields: `name`, `description`,
  `license`, `metadata` (plus `compatibility` and `allowed-tools` if they are
  ever needed). Put custom data under `metadata`. Quote any value that
  contains `: `.
- Never put tool-specific syntax in canonical files. `scripts/sync.py`
  translates agents and commands.
- Never hardcode stack commands. Refer to `AGENTS.md` or `make <target>`.
  The new-project templates guarantee that the uniform targets
  `setup lint format typecheck test build audit` exist.
- Script paths are relative to the skill's own folder (the agent knows where
  the skill was loaded from; in Claude Code it is `${CLAUDE_SKILL_DIR}`).
  The validator accepts four forms and checks each resolves:
  `scripts/x.py` (this skill), `../<skill>/scripts/x.py` (a sibling skill),
  `<factory_root>/...` and `<worktree>/...` (the factory clone, for `meta-*`
  skills), and `<skills-dir>/<skill>/scripts/x.py`.

## 2. Descriptions decide triggering
The agent sees only `name` and `description` until it loads the skill.
Every session pays for every description, so keep them short:
- Shape: one *what* clause, then "Use when ..." with the words users
  actually type, then, if another skill is close, "Not for ... (use X)".
  Put content lists (tools, file names, steps) in the body, not here.
- Budget: aim for 350 chars or less (250 for stack skills); the validator
  errors above 500 and warns when the whole listing passes 8,000 chars
  (`python3 scripts/measure.py`). No `<` or `>`.
- **One owner per trigger phrase.** When two skills could match ("test
  plan", "open a PR", "changelog", "alerts", "plan", "slow"), one claims it
  and the other says "Not for ...". Add the pair as a near-miss eval.
- Names matter as much as descriptions: Codex lists only names by default
  (docs/compatibility.md), so `<phase>-<topic>` must say what the skill is.
- If a skill does not trigger in evals, fix the description before anything
  else.

## 3. Progressive disclosure, concise bodies
- `SKILL.md` stays under 500 lines; the validator warns above 300 body lines
  (most are 60–150). Reference files over 100 lines start with a
  `## Contents` list. Agent roles preload at most 2 skills (`skills:`) and
  name the rest in `load_on_demand:`. The agent is smart:
  write only what it would not otherwise know (order, gates, conventions,
  sharp edges).
- Put long checklists and reference material in `references/` and link them
  from the step that needs them. Links go only one level deep.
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
  docs and release notes, one comma-separated string), and `verified`
  (`"YYYY-MM-DD"`, quoted). The validator rejects a skill without them.
  Every `metadata` value is a string (agentskills.io): lists are
  comma-separated.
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
Every skill has `evals/<name>.json` (see `evals/README.md`): at least three
should-trigger queries, near-miss should-not-trigger queries, and the
expected-behavior assertions. Measure a description change against its base in one run:
`python3 scripts/trigger_evals.py --bare --compare-skills-dir <base skills>`
(see `evals/README.md`), and check output quality in at least two tools.
