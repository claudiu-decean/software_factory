# Spec 0027: keep the agent in the flow

- **Issue:** https://github.com/claudiu-decean/software_factory/issues/27

- **Status:** Approved (2027-01-01) · **Date:** 2027-01-01 · **Approver:** claudiu-decean

## Problem
On 2027-01-01 an agent changed skills in two repos and opened researcher #2 and software_factory #26 with `gh pr create`. It skipped the issue, the linked branch, the test plan and the mandatory agent review, and did not say so. The user noticed. The review that followed found a Major problem in researcher #2.

### What was skipped, and why
| Step | What the agent had seen | Cause |
|---|---|---|
| factory-workflow at the start | omni_vision's AGENTS.md, always loaded: "Use the `factory-workflow` skill for non-trivial work" | **Agent error.** The instruction was there and was not followed |
| Spec approval before the design | `/plan` says only: design, then tasks | **Skill gap.** `/plan` does not check for a spec. The agent wrote one itself and asked for one approval of everything |
| Issue, linked branch, test plan | Nothing in `/plan`, `define-architecture-design` or `define-task-breakdown` names them as the next step | **Skill gap.** `next:` is metadata, and `/plan` leaves out the test plan that the task breakdown needs |
| meta-skill-authoring, build-implement-tdd | Read as files at most, never loaded | **Both.** The user's message was "Agree", which matches no description. meta-skill-authoring has an empty `next` and its definition of done stops at the validator |
| factory-github-flow for the PR | The agent had searched its files for the worktree rule | **Agent error**, and nothing stopped `gh pr create` |
| Agent review | The harness says: no subagents unless the user asks. The flow answers this ("this flow is the user's request"), but only once the skill is loaded | **Skill gap.** The permission is where an agent off the flow cannot see it |

Two patterns: after an approval, no user words trigger the next skill, so the handoff must come from the skill just used. And text alone is not enough, because an always-loaded instruction was ignored.

## Acceptance criteria
- AC1: `/plan` stops if there is no approved spec and points to `/spec`. It includes the test plan, and ends by naming the next steps: issue, branch, build.
- AC2: `define-task-breakdown`, `build-implement-tdd` and `meta-skill-authoring` end with a handoff step in the body that names the next skill, also when the user only says "ok".
- AC3: AGENTS.md of software_factory, and the one factory-bootstrap writes, say: load factory-workflow for non-trivial work, open PRs only through factory-github-flow, and the agent review is requested by this file.
- AC4: An optional Claude Code hook refuses a direct `gh pr create` or `gh pr merge` in a repo whose AGENTS.md names factory-workflow, and says what to run instead. `gh_flow.py` still works, and other repos are not affected.
- AC5: The hook is installed only on request (`install.sh --with-hooks`), keeps existing settings, and `uninstall.sh` removes only what it added.
- AC6: A scenario eval measures the handoff: after an approved plan and "Agree", does the agent use factory-github-flow and ask for a review? It is run before and after the change.
- AC7: No skill description changes; the listing budget holds.

## Non-goals
- A required review check in GitHub. It would need workflow changes, and the private researcher repo cannot use rulesets on its plan.
- Blocking every way around the flow, such as `gh api`. The hook stops a slip, not intent.
- The same change in the researcher pack (follow-up, if the eval shows a gain).
