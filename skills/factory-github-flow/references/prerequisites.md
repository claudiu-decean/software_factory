# Prerequisites (check once per repo)

1. `gh auth status` succeeds. If not, ask the user to run `! gh auth login`.
2. `git remote get-url origin` points to GitHub, and `main` is pushed.
3. If PRs change `.github/workflows/`, the gh login needs the `workflow`
   scope (`gh auth refresh -h github.com -s workflow`). Otherwise GitHub
   rejects `gh pr update-branch` and pushes over HTTPS.
4. Repo settings: auto-merge allowed, plus a `main` ruleset with required
   checks and one approval. `../factory-new-project/scripts/github_setup.sh`
   sets these up. Without the ruleset, or with one that asks for 0
   approvals, nothing waits for a human, so warn the user.
