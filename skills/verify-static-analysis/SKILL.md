---
name: verify-static-analysis
description: >-
  Runs and triages static analysis: linters, type checkers, CodeQL, Semgrep,
  and language security analyzers (bandit, gosec, SpotBugs, clippy, .NET
  analyzers). Classifies each finding as a true positive, false positive, or
  won't-fix, fixes the real ones, and suppresses false positives with a
  written justification. Use when CI code scanning fails, when there are
  CodeQL or Semgrep alerts or a lint backlog, or when the user says "static
  analysis", "SAST", "code scanning", "alerts", or "fix lint".
license: MIT
metadata:
  phase: verify
  version: 1.0.0
  inputs: [scanner output, SARIF, GitHub code scanning alerts]
  outputs: [fixes, justified suppressions, triage summary]
  next: [verify-code-review]
---

# Static analysis triage

## Procedure
1. **Collect findings.**
   - Locally: `make lint typecheck audit`; `semgrep scan --config p/default --error`
     (if installed).
   - GitHub alerts: `gh api repos/{owner}/{repo}/code-scanning/alerts --paginate -q '.[] | select(.state=="open")'`
   - SARIF from CI artifacts.
2. **Group** by rule, then sort by severity and by how many places it occurs.
   A single rule firing 40 times usually means one systemic fix or one config
   change.
3. **Triage each group:**
   - **True positive**: fix the code. Prefer the fix the rule suggests.
     Add a test when the fix changes behavior.
   - **False positive**: suppress at the narrowest scope (one line), with
     the rule id and a reason, e.g. `# nosemgrep: <rule-id> -- input is a constant enum`
     or `// codeql[js/xss] -- value is escaped by renderSafe()`. For GitHub
     alerts, dismiss them with a reason.
   - **Won't fix / accepted risk**: needs a human decision. Record it in
     the triage summary with an owner.
4. **Fix systemic issues in config**, not with blanket suppressions: tune
   the rule set, exclude generated code paths, and set a baseline for legacy
   code so that new code stays clean.
5. **Re-run** the scanners until the scope you are working on is clean.
6. **Summarize**: a table of rule, count, classification, and action.

## Rules
- Never disable a rule globally to make CI green without approval.
- Never suppress security findings without a written justification.
- Do not "fix" type errors with `any`, `# type: ignore`, or `!` unless you
  add a justification comment.
- Ratchet: new code must have zero findings; legacy debt is tracked and
  reduced over time.

## Definition of done
- [ ] Every finding in scope classified
- [ ] True positives fixed; suppressions are narrow and justified
- [ ] Scanners re-run and clean for the scope
- [ ] Triage summary delivered
