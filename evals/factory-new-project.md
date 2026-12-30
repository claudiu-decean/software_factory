# Eval: factory-new-project

## Should trigger
- "Create a new Python API project called billing-api."
- "Start a new TypeScript library from scratch with CI."
- "Scaffold a Go CLI with GitHub Actions and security scanning."

## Should not trigger
- "Add a GitHub Actions workflow to my existing repo."

## Expected behavior
- [ ] Interviews for name, type, stack, license, GitHub, Docker in one batch
- [ ] Runs scaffold.py with --dry-run before writing
- [ ] Generated repo includes ci, codeql, semgrep, dependency-review, secrets, scorecard, sbom, release, pr-title workflows
- [ ] Runs make setup lint typecheck test build and reports results
- [ ] Asks before creating the GitHub repo; github_setup.sh applies ruleset + security features
