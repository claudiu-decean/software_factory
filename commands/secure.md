---
description: Security review plus static analysis triage
argument-hint: "[path | PR | 'alerts']"
---

Use verify-security-review, then verify-static-analysis, on: $ARGUMENTS (if empty: the current branch)
Run the available scanners, threat-model the entry points, and report the
findings with CWE, severity, and fix.
