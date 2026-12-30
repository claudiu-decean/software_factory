# Eval: ship-ci-cd-pipeline

## Should trigger
- "CI is red on main, fix it."
- "Add GitHub Actions to this repo."
- "Speed up our pipeline and harden it."

## Should not trigger
- "Write unit tests for the parser."

## Expected behavior
- [ ] Reuses factory reference workflows / --retrofit
- [ ] Top-level permissions contents: read; job-level elevation
- [ ] Actions pinned to SHAs (or instructs to pin)
- [ ] Fixes root cause instead of continue-on-error
