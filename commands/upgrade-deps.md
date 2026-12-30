---
description: Audit and safely upgrade dependencies in risk-ordered batches
argument-hint: "[ecosystem | package | CVE]"
---

Use the ops-dependency-upgrade skill for: $ARGUMENTS (if empty: all dependencies)
Audit, batch by risk (majors separately), keep the full suite green, and open
one PR per batch.
