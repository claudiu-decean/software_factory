# Eval: factory-github-flow

## Should trigger
- "The spec is approved, create the GitHub issue for it."
- "Start work on issue #57 with a linked branch."
- "Open the PR for spec 57 and turn on auto-merge."

## Should not trigger
- "Explain what a pull request is."

## Expected behavior
- [ ] Checks `gh auth status` and the remote before acting; previews with --dry-run when unsure
- [ ] Issue has AC checkboxes; uses sub-issues for more than 5 tasks or any [P] task
- [ ] Spec folder renamed to <issue#>-<slug>, with the issue link in spec.md and status.md
- [ ] Branch created with `gh issue develop` (linked to the issue)
- [ ] PR body has Closes #n and the test plan; auto-merge enabled; never approves or merges manually
