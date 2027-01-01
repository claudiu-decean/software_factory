---
name: meta-skill-authoring
description: >-
  Creates or improves factory skills, agents and commands. Use for a new skill
  or bad triggering. Not for languages (use meta-stack-skill).
license: MIT
metadata:
  phase: meta
  version: 1.0.0
  inputs: the workflow or expertise to capture
  outputs: skills/<name>/SKILL.md (+ references, templates, scripts), evals/<name>.json
  next: factory-github-flow
---

# Skill authoring

## Procedure
1. **Start from a real need.** Write down 3 example user requests that should
   trigger the skill, and 1 that should not.
2. **Name it** `<phase>-<topic>` (phases: factory, define, build, verify,
   ship, ops, meta): lowercase letters and hyphens, at most 64 characters,
   identical to the folder name.
3. **Write the description** (third person, about 200 characters, at most
   500, no `<` or `>`). It is the only thing agents see before deciding to
   load the skill: *what it does* in one clause, then "Use when ..." or
   "Use for ..." with the trigger words users type. Leave content lists
   to the body. All descriptions share an 8,000-character listing budget.
   If a trigger is also another skill's, record the pair in
   `evals/overlaps.json` and end the other description with
   "Not for ... (use <owner>)".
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
   added by `<factory_root>/scripts/sync.py`, never by hand.
6. **Write the eval** `evals/<name>.json` (format in `<factory_root>/evals/README.md`):
   3+ should-trigger prompts, a near-miss should-not-trigger prompt whose
   `expect` names the skill that owns it, and the expected-behavior checklist.
7. **Validate and sync** (`<factory_root>` is the factory repo checkout):
   `python3 <factory_root>/scripts/validate.py && python3 <factory_root>/scripts/sync.py`.
8. **Measure triggering:** `python3 <factory_root>/scripts/trigger_evals.py --skills <name>`
   must reach an 80% trigger rate with no false triggers. Check one more
   tool by hand. If it misses, fix the description first.
9. **Hand off.** A skill change is a code change: branch, PR and agent review
   with factory-github-flow, also when the user only says "ok".

## Agents and commands
- Agents: `agents/<name>.md` with frontmatter `name`, `description`,
  `access` (`read-only` | `read-write`), `skills` (at most 2 core skills,
  preloaded on every spawn), and `skills_on_demand` (named in the prompt,
  loaded only when needed); the body is the role prompt.
- Commands: `commands/<name>.md` with frontmatter `description` and
  `argument-hint`, and a body that uses `$ARGUMENTS`. Keep commands thin:
  they invoke a skill.

## Definition of done
- [ ] Validator passes; sync regenerated the adapters
- [ ] Eval JSON written with a near miss; `trigger_evals.py` ≥ 80% for the skill; one more tool checked by hand
- [ ] README skill table updated
- [ ] PR opened with factory-github-flow, and a separate agent's review posted
