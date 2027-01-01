# Worktrees: parallel work with a clean main checkout

## Before the first file
Start in a worktree of your own **before you write anything in the repo**. A
spec, design, ADR or plan counts, not only code: the main checkout may be
running a job or be in use by the user or another session, and you often
cannot tell.

**First look for earlier work** with `git worktree list`. If this work
already has a worktree, continue there. If its spec is untracked in the main
checkout, move that folder into the new worktree.

```bash
main=$(git worktree list --porcelain | sed -n '1s/^worktree //p')
git fetch -q origin main
git worktree add --detach "$main.worktrees/<slug>" origin/main
```
- Work there from now on. If your tool can switch its session to a folder, do
  it (Claude Code: `EnterWorktree` with the path; this rule is the instruction
  it asks for).
- Without a remote, use `main` instead of `origin/main` and skip the fetch.
- Fill in the Worktree line of `status.md`.
- It has no branch yet. Once the issue exists, run
  `gh_flow.py branch docs/specs/<n>-<slug>` inside it, without `--worktree`.
- Ignored files are missing: run the project's setup. Read data and
  checkpoints from the main checkout by absolute path, but write nothing there.
- Skip this only if you are already in a linked worktree, if the user asks
  for the current checkout, or if the work continues a branch that is checked
  out here. Say which.

## A worktree for an issue

`gh_flow.py branch <target> --worktree` links the branch to the issue on
GitHub, checks it out in a separate folder,
`../<repo>.worktrees/<n>-<slug>` (override with `--path`), and leaves the
current checkout alone. An untracked spec folder moves into the worktree
with the work, and the state file records the path.

## When to add `--worktree`
Not if you already started in a worktree: you would get a second one, and
`cleanup` would not remove the first. Otherwise, when
- several issues or `[P]` sub-issues are worked on at once (one worktree
  per sub-issue and agent);
- the human keeps working in the main checkout;
- an agent extends another repo (for example the factory itself) while
  staying in the current project.

## Rules
- **Work inside the worktree.** Run every command, commit, and push from
  that folder. Each worktree has its own working tree but shares the git
  history.
- **Tool-native isolation.** Claude Code subagents can run with
  `isolation: worktree`. Other tools (Codex, Copilot, Gemini) use this
  script. Do not nest worktrees inside the repository.
- **After the merge,** run `gh_flow.py cleanup <pr>`. It removes the
  worktree (refusing if there are uncommitted changes, unless `--force`).
