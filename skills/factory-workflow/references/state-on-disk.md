# State on disk

Keep progress in files, not only in context, so any agent (or a fresh
session) can resume:
```
docs/specs/<id>-<slug>/
  spec.md            # phase 1 (Issue / PR links filled in automatically)
  design.md          # phase 3
  test-plan.md       # phase 4, status column updated during build
  tasks.md           # phase 5, checkboxes updated as you go
  status.md          # current phase, gate log, decisions, issue/branch/PR links
  .github-flow.json  # issue, sub-issues, branch, PR (written by gh_flow.py)
```
Before the issue exists, `<id>` is the next free 4-digit number. After the
issue phase, it is the issue number. Template:
[status-template.md](status-template.md).
