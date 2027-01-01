# Design 0027: keep the agent in the flow

- **Spec:** ./spec.md · **Status:** Approved (2027-01-01) · **Date:** 2027-01-01

## Options considered
| Option | Pros | Cons | Risk | Effort |
|---|---|---|---|---|
| A. Handoff text in commands, skills and AGENTS.md | Works in all four tools; small | The agent already ignored one such line | Low | Small |
| B. A hook that refuses a direct `gh pr create` or `gh pr merge` | Acts at the exact moment of the slip | Claude Code only; changes user settings | Medium | Medium |
| C. A required CI check for the agent review | Independent of the tool | Not possible for the private repo; needs workflow edits in every repo | Medium | Large |
| D. Merge the phases into one large skill | No handoffs | Breaks one owner per procedure and the body budget | High | Large |

**Decision: A and B.** A fixes the gaps, B catches the case A cannot. C can come later.

## Changes
**Handoffs (A).** One last step in each body, for example in `define-task-breakdown`:
> **Hand off.** After approval, even a plain "ok", continue with factory-github-flow (`issue`, then `branch`), then build-implement-tdd. If you skip a step, say which and why.

- `build-implement-tdd` hands off to the self-verify phase, then factory-github-flow `pr` and the agent review.
- `meta-skill-authoring`: same, and its definition of done requires the PR and the review.
- `commands/plan.md`: check for an approved spec, design, test plan, tasks, handoff.
- AGENTS.md (this repo and the bootstrap template): a "Flow" section of three lines. It is the one place loaded before any skill, so the permission for the reviewer agent belongs there.

**Hook (B).** `hooks/pr_guard.py`, stdlib Python 3.9, `PreToolUse` on `Bash`:
1. Read `tool_input.command` and `cwd` from stdin.
2. Exit 0 unless the command runs `gh pr create` or `gh pr merge`. `gh pr merge <n> --disable-auto` stays allowed, because the flow needs it.
3. Exit 0 unless AGENTS.md at the git top level names `factory-workflow`.
4. Otherwise exit 2. Claude gets the reason from stderr: "Use factory-github-flow: gh_flow.py pr, then a separate reviewer agent." The user can still run the command themselves.

The command is split with `shlex`, so the words inside a commit message or a file do not match. Following a `cd` in the same command is best effort: a literal `cd <path> &&` is used as the folder.

`gh_flow.py` starts `gh` itself, and the hook reads the command given to the tool, so it should not be blocked. The documentation does not say this, so TC7 tests it. The documentation does say that hooks also run in subagents. It does not say how they behave in auto mode, so TC9 checks that.

Source: https://code.claude.com/docs/en/hooks (read 2027-01-01).

## Error handling
Invalid input or any exception: exit 0. A broken guard must not block all shell work. Unparsable shell text: fall back to allowing it.

## Security
The hook only reads; it never runs the command it inspects. The installer edits `~/.claude/settings.json`: it backs the file up, adds one entry, and refuses a file that is not valid JSON.

## Test approach
See ./test-plan.md.

## Rollout and rollback
Text ships with a merge (installed skills are symlinks). The hook is opt-in. Roll back with a revert, or `uninstall.sh` for the hook.

An ADR is not needed: both parts are small and reversible.

## Risks and open questions
- The scenario eval costs model calls and varies between runs: at least 5 runs per side.
- If A alone reaches 5/5, B may not be worth its upkeep. Decide after T3.
