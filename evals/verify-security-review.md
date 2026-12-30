# Eval: verify-security-review

## Should trigger
- "Do a security review of the auth changes."
- "Check this service for OWASP top 10 issues."
- "Threat model the new webhook endpoint."

## Should not trigger
- "Make the page load faster."

## Expected behavior
- [ ] Builds a threat model of entry points
- [ ] Runs available scanners or notes their absence
- [ ] Findings have exploit scenario, CWE/OWASP, severity, fix
- [ ] Never prints discovered secrets
