# Eval: verify-code-review

## Should trigger
- "Review PR #128."
- "Check my changes on this branch before I merge."
- "Is this diff LGTM?"

## Should not trigger
- "Write the code for feature X."

## Expected behavior
- [ ] Reads intent (PR/spec) and surrounding code
- [ ] Findings have file:line, severity, scenario, fix
- [ ] Unverified concerns phrased as questions
- [ ] Read-only; ends with a verdict
