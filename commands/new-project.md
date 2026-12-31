---
description: Create a new repo with CI and security scanning
argument-hint: "<name> [stack] [notes]"
---

Use the factory-new-project skill to create a new project.
Request: $ARGUMENTS

Interview me for any missing details (name, type, stack, license, GitHub
owner and visibility, Docker), then preview with --dry-run, scaffold, make
`make setup lint typecheck test build` green, and ask before creating the
GitHub repository.
