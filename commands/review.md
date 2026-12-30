---
description: Severity-ranked code review of a diff or PR, posted to the PR
argument-hint: "[PR number | branch | path]"
---

Use the verify-code-review skill to review: $ARGUMENTS (if empty: the current branch against main)
Stay read-only on files. Report the findings most severe first, with file:line and a
fix, and end with a verdict. If the target is a GitHub PR, post the report with
factory-github-flow (`gh_flow.py review <pr> --file <report> --event request-changes`
if there are Blocker or Major findings, otherwise `--event comment`; always add
`--commit <the full SHA you reviewed>`). Never approve.
