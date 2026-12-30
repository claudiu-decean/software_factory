# Eval: factory-bootstrap

## Should trigger
- "Set up this repo so agents know how to build and test it."
- "We have no AGENTS.md, create one."
- "Agents keep guessing our test command, fix that."

## Should not trigger
- "Create a brand-new Go service from scratch."

## Expected behavior
- [ ] Runs each discovered command once and records the result
- [ ] AGENTS.md has commands, structure, conventions, boundaries
- [ ] CLAUDE.md/GEMINI.md contain @AGENTS.md
- [ ] Reports gap list and asks before retrofitting
- [ ] Overwrites nothing without showing a diff
