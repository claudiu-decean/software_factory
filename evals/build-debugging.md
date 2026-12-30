# Eval: build-debugging

## Should trigger
- "The login test fails intermittently on CI, find out why."
- "Why does /orders return 500 for some users?"
- "This function returns the wrong total, debug it."

## Should not trigger
- "Add a new endpoint for invoices."

## Expected behavior
- [ ] Builds a minimal reproduction (ideally a failing test)
- [ ] States hypotheses one at a time with evidence
- [ ] Identifies root cause, not just trigger
- [ ] Regression test fails before and passes after the fix
