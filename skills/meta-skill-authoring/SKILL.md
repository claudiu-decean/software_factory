---
name: meta-skill-authoring
description: >-
  Creates or improves software factory skills, agents, and commands so they
  work across Claude Code, Codex, Copilot, and Gemini: correct SKILL.md
  frontmatter, trigger-rich descriptions, concise procedures, progressive
  disclosure with references, deterministic scripts, evals, and passing the
  validator. Use when adding a new skill to the factory, editing an existing
  skill, or when the user says "new skill", "improve this skill", or "add an
  agent or command".
license: MIT
metadata:
  phase: meta
  version: 1.0.0
  inputs: [the workflow or expertise to capture]
  outputs: [skills/<name>/SKILL.md (+ references, templates, scripts), evals/<name>.md]
  next: []
---

# Skill authoring

## Procedure
1. **Start from a real need.** Write down 3 example user requests that should
   trigger the skill, and 1 that should not.
2. **Name it** `<phase>-<topic>` (phases: factory, define, build, verify,
   ship, ops, meta): lowercase letters and hyphens, at most 64 characters,
   identical to the folder name.
3. **Write the description** (at most 1024 characters, third person). It is
   the only thing agents see before deciding to load the skill:
   *what it does*, then "Use when ..." with concrete triggers and keywords.
4. **Write the body** from [templates/skill-template.md](templates/skill-template.md):
   - When to use / when not, then a numbered imperative procedure, then
     rules, then the definition of done (a checklist)
   - Under 500 lines; aim for 60–150. Assume the agent is smart: include only
     what it would not already know (project conventions, gates, order,
     sharp edges).
   - Move long material into `references/*.md` and link it from the step
     where it is needed (one level deep).
   - Put output skeletons in `templates/`. Deterministic or fragile
     operations go in `scripts/` (Python stdlib or POSIX shell; print clear
     errors).
   - Never hardcode stack commands. Refer to `AGENTS.md` or `make <target>`.
5. **Frontmatter**: only `name`, `description`, `license`, `metadata`
   (`phase`, `version`, `inputs`, `outputs`, `next`). Tool-specific fields are
   added by `scripts/sync.py`, never by hand.
6. **Write the eval** `evals/<name>.md`: the trigger prompts, a non-trigger
   prompt, and the expected-behavior checklist.
7. **Validate and sync**: `python3 scripts/validate.py && python3 scripts/sync.py`.
8. **Test it in at least two tools.** Start a fresh session, use a trigger
   prompt, confirm the skill loads and the checklist passes. Iterate on the
   description if it does not trigger.

## Agents and commands
- Agents: `agents/<name>.md` with frontmatter `name`, `description`,
  `access` (`read-only` | `read-write`), and `skills` (list); the body is the
  role prompt.
- Commands: `commands/<name>.md` with frontmatter `description` and
  `argument-hint`, and a body that uses `$ARGUMENTS`. Keep commands thin:
  they invoke a skill.

## Definition of done
- [ ] Validator passes; sync regenerated the adapters
- [ ] Eval written; triggers verified in at least 2 tools
- [ ] README skill table updated
