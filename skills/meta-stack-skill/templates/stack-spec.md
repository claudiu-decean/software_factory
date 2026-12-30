# Spec 0000: Stack skill stack-<name>

- **Status:** Approved (requested by project <project> during setup)
- **Issue:** <link>
- **PR:** <link>

## Problem
Project <project> uses <language/framework>, and the factory has no `stack-<name>` skill.

## Users and stories
### S1: Detailed stack skill
As an agent working in a <language/framework> project, I want a detailed, source-cited skill, so that tooling, tests, security, and delivery follow vetted practice.

**Acceptance criteria**
- AC1.1: Given the factory, then `skills/stack-<name>/SKILL.md` exists with the required sections, `sources`, and a `verified` date, and the validator passes.
- AC1.2: Given the skill, then it covers integration testing for the stack's typical boundaries (database, HTTP, queue).
- AC1.3: Given `evals/stack-<name>.json`, then it lists should-trigger prompts and a near-miss should-not-trigger prompt for a neighboring stack skill.
<!-- New language only: -->
- AC1.4: Given `scaffold.py --stack <lang>`, then a project is generated whose `make lint typecheck test build` passes.
