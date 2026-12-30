# Eval: ops-dependency-upgrade

## Should trigger
- "Dependabot opened 30 PRs, handle them."
- "Upgrade React from 18 to 19."
- "Fix the CVE alerts in our Python deps."

## Should not trigger
- "Add a new dependency for PDF generation."

## Expected behavior
- [ ] Runs audit and prioritizes exploitable CVEs
- [ ] Majors isolated in separate PRs with changelog review
- [ ] Lockfiles updated by tooling
- [ ] Full suite green per batch
