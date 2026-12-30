# Worktrees: parallel work with a clean main checkout

`gh_flow.py branch <target> --worktree` links the branch to the issue on
GitHub, checks it out in a separate folder,
`../<repo>.worktrees/<n>-<slug>` (override with `--path`), and leaves the
current checkout alone. An untracked spec folder moves into the worktree
with the work, and the state file records the path.

## Use a worktree when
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
