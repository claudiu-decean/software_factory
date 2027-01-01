# Design 0027: keep the agent in the flow

- **Spec:** ./spec.md · **Status:** Approved (2027-01-01) · **Date:** 2027-01-01

## Options considered
| Option | Pros | Cons | Risk | Effort |
|---|---|---|---|---|
| A. Handoff text in commands, skills and AGENTS.md | Works in all four tools; small | The agent already ignored one such line | Low | Small |
| B. A hook that refuses a direct `gh pr create` or `gh pr merge` | Acts at the exact moment of the slip | Claude Code only; changes user settings | Medium | Medium |
| C. A required CI check for the agent review | Independent of the tool | Not possible for the private repo; needs workflow edits in every repo | Medium | Large |
| D. Merge the phases into one large skill | No handoffs | Breaks one owner per procedure and the body budget | High | Large |

**Decision: A.** First A and B; B was dropped after the eval, because no run opened a PR by hand. C can come later.

## Changes
**Handoffs (A).** One last step in each body, for example in `define-task-breakdown`:
> **Hand off.** After approval, even a plain "ok", continue with factory-github-flow (`issue`, then `branch`), then build-implement-tdd. If you skip a step, say which and why.

- `build-implement-tdd` hands off to the self-verify phase, then factory-github-flow `pr` and the agent review.
- `meta-skill-authoring`: same, and its definition of done requires the PR and the review.
- `commands/plan.md`: check for an approved spec, design, test plan, tasks, handoff.
- AGENTS.md (this repo and the bootstrap template): a "Flow" section of three lines. It is the one place loaded before any skill, so the permission for the reviewer agent belongs there.

**Hook (B).** Not built; see Dropped in the spec. The hook design is in the git history of this file.

## Test approach
See ./test-plan.md.

## Rollout and rollback
Text ships with a merge (installed skills are symlinks). Roll back with a revert.

An ADR is not needed: the change is small and reversible.

## Risks and open questions
- The scenario eval costs model calls and varies between runs: at least 5 runs per side.
