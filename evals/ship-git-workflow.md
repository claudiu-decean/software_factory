# Eval: ship-git-workflow

## Should trigger
- "Commit these changes and open a PR."
- "Write a commit message for this diff."
- "Rebase my branch on main and push."

## Should not trigger
- "Design the database schema."

## Expected behavior
- [ ] Works on a feature branch, never main
- [ ] Conventional Commit messages
- [ ] Re-runs verify after rebase
- [ ] PR uses the template and links the spec
- [ ] Asks before force-push or merge
