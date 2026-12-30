# Eval: build-implement-tdd

## Should trigger
- "Implement task T2 from tasks.md."
- "Add a discount field to the checkout API, TDD please."
- "Code the CSV export function."

## Should not trigger
- "Review my PR."

## Expected behavior
- [ ] Runs verify commands on clean tree first
- [ ] Writes failing test and observes the failure before implementing
- [ ] Runs lint/typecheck/tests before each commit
- [ ] Uses Conventional Commits
- [ ] Never weakens tests to pass
