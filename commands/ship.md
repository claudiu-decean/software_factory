---
description: "Finish the change: docs, conventional commits, rebase, open the PR, get the agent review, turn on auto-merge"
argument-hint: "[spec dir or id]"
---

For $ARGUMENTS: use ship-documentation to update the docs, then ship-git-workflow:
rebase on main, re-run the verify commands, push (ask me first), and open the PR
with factory-github-flow (`gh_flow.py pr <spec-dir>`), which adds Closes #n and
the test plan. Then follow its step 4: a separate reviewer agent reviews the PR,
and only after that turn on auto-merge. Report `gh_flow.py status <pr>`.
