# Eval: verify-static-analysis

## Should trigger
- "CodeQL is failing on my PR, triage the alerts."
- "Fix the 200 lint warnings in src/."
- "Go through our Semgrep findings."

## Should not trigger
- "Write a new test suite for the parser."

## Expected behavior
- [ ] Groups findings by rule
- [ ] Classifies each as true/false positive or won't-fix
- [ ] Suppressions are line-scoped with rule id and reason
- [ ] Re-runs scanners until scope is clean
