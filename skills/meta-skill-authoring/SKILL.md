---
name: meta-skill-authoring
description: >-
  Creates or improves factory skills, agents, and commands that work across
  Claude Code, Codex, Copilot, and Gemini. Use when adding or editing a
  factory skill, agent, or command. Not for stack skills (use meta-stack-
  skill).
license: MIT
metadata:
  phase: meta
  version: 1.0.0
  inputs: the workflow or expertise to capture
  outputs: skills/<name>/SKILL.md (+ references, templates, scripts), evals/<name>.json
  next: 
---

# Skill authoring

## Procedure
1. **Start from a real need.** Write down 3 example user requests that should
   trigger the skill, and 1 that should not.
2. **Name it** `<phase>-<topic>` (phases: factory, define, build, verify,
   ship, ops, meta): lowercase letters and hyphens, at most 64 characters,
   identical to the folder name.
3. **Write the description** (aim for 350 chars or less, third person; no
   `<` or `>`). Every session loads it: one *what* clause, then "Use when
   ..." with the words users type, then "Not for ... (use X)" if another
   skill is close. Content lists belong in the body.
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
   (`phase`, `version`, `inputs`, `outputs`, `next`; every value a string,
   lists comma-separated). Tool-specific fields are
   added by `<factory_root>/scripts/sync.py`, never by hand.
6. **Write the eval** `evals/<name>.json`: 3+ should-trigger queries,
   near-miss should-not-trigger queries (from the closest sibling skill), and
   the expected-behavior assertions. Run
   `python3 <factory_root>/scripts/trigger_evals.py --bare --skills <name>`.
7. **Validate and sync**: `python3 <factory_root>/scripts/validate.py && python3 <factory_root>/scripts/sync.py`.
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
