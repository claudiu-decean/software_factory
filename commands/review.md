---
description: Severity-ranked code review of a diff or PR
argument-hint: "[PR number | branch | path]"
---

Use the verify-code-review skill to review: $ARGUMENTS (if empty: the current branch against main)
Stay read-only. Report the findings most severe first, with file:line and a
fix, and end with a verdict.
