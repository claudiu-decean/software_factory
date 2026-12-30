# Eval: ship-release-management

## Should trigger
- "Cut release 2.3.0."
- "Prepare release notes for this sprint."
- "We need a hotfix for the login bug in prod."

## Should not trigger
- "Refactor the release module code."

## Expected behavior
- [ ] Determines SemVer bump from commits
- [ ] Verifies CI/security/SBOM on release commit
- [ ] Writes rollback plan
- [ ] Never tags or deploys without approval
