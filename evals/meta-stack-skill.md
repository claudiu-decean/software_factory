# Eval: meta-stack-skill

## Should trigger
- "Create a new Elixir/Phoenix service with the factory." (no stack-elixir skill)
- "We're adding FastAPI to this Python project; does the factory cover it?"
- "stack_coverage.py says stack-python-django is missing."

## Should not trigger
- "Add a new endpoint to this Python service." (covered stack, no gap)

## Expected behavior
- [ ] Runs stack_coverage.py first and reports the gap and factory root
- [ ] Asks the user once before creating the factory issue and PR
- [ ] Works in a factory worktree created by `gh_flow.py branch --worktree`; never edits installed copies
- [ ] The skill cites official sources with a verified date and passes validate.py; an eval is added
- [ ] Continues the project with the draft and says it is pending review
- [ ] After merge: pull --ff-only, install.sh --global, gh_flow.py cleanup, coverage reports `action: none`
