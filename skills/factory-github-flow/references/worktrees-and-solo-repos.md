# Worktrees and solo repos

## Worktrees (parallel work, clean main checkout)
`--worktree` links the branch to the issue on GitHub. It checks the branch
out in a separate folder, `../<repo>.worktrees/<n>-<slug>` (override with
`--path`), and leaves the current checkout alone. An untracked spec folder
moves into the worktree with the work; the state records the path.
- **Use it when** several issues or `[P]` sub-issues are worked on at once
  (one worktree per sub-issue and agent), when the human keeps working in the
  main checkout, or when an agent extends another repo (for example the
  factory itself) while staying in the current project.
- **Work inside the worktree**: run every command, commit, and push from
  that folder. Each worktree has its own working tree but shares the git
  history.
- **Tool-native isolation**: Claude Code subagents can run with
  `isolation: worktree`. Other tools (Codex, Copilot, Gemini) use this
  script. Do not nest worktrees inside the repository.
- **After merge**: `gh_flow.py cleanup <pr>` (see step 6).

## Solo repos (you are the only maintainer)
GitHub also refuses `request-changes` from the PR author.
  When the agent uses the owner's token, the script then posts a comment
  that starts with a **Verdict: request changes** banner (`"fallback": true`
  in the output). Treat it as blocking.
- GitHub blocks approving your own PR, so the human approval gate happens in
  chat: the user reads the posted review and tells the agent to proceed; the
  agent then enables auto-merge (`gh_flow.py automerge <pr>`). Configure the
  `main` ruleset with required checks and **0** approvals in that case, and
  never enable auto-merge before the user's go-ahead.
- If PRs change `.github/workflows/`, `gh pr update-branch` needs the gh
  login's `workflow` scope (`gh auth refresh -h github.com -s workflow`).
