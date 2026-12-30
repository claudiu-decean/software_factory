# Eval: build-refactoring

## Should trigger
- "Clean up this 300-line function."
- "Refactor the payment module to remove duplication."
- "Pay down tech debt in utils/ without changing behavior."

## Should not trigger
- "Add retry logic to the HTTP client."

## Expected behavior
- [ ] Ensures test safety net (adds characterization tests if needed)
- [ ] Applies one named refactoring per step with tests green
- [ ] No behavior changes mixed into refactor commits
