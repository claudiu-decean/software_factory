# Eval: factory-workflow

## Should trigger
- "Take issue #42 (export invoices as CSV) from idea to PR."
- "Build a rate limiter for our API end to end."
- "I don't know where to start with this feature request: <text>"

## Should not trigger
- "What does the factory-workflow skill do?"

## Expected behavior
- [ ] Reads AGENTS.md and identifies verify commands first
- [ ] Classifies the track via the routing table
- [ ] Creates docs/specs/<id>-<slug>/ with status.md
- [ ] Stops for human approval after the spec
- [ ] Does not write code before the spec gate
