---
name: verify-security-review
description: >-
  Security review of code changes or a whole codebase: injection, broken
  authentication or authorization, secrets exposure, unsafe deserialization,
  SSRF, insecure crypto, dependency and supply-chain risk, and misconfiguration,
  mapped to OWASP Top 10 and CWE with severity and fixes. Use before release,
  for PRs touching auth, data, or external input, or when the user mentions
  security, vulnerabilities, a pentest, OWASP, secrets, or threat modeling.
license: MIT
metadata:
  phase: verify
  version: 1.0.0
  inputs: [diff or path, architecture notes]
  outputs: [security report (templates/security-report.md)]
  next: [verify-static-analysis, ship-git-workflow]
---

# Security review

## Procedure
1. **Scope and threat model.** Identify assets (data, credentials), entry
   points (HTTP, CLI args, files, queues, webhooks), trust boundaries, and
   actors. Do a quick STRIDE pass per entry point.
2. **Automated signals first.** Run what the repo has: `make audit`, CodeQL
   or Semgrep results, `gitleaks detect`, and the dependency audit
   (`npm audit`, `pip-audit`, `govulncheck`, `cargo audit`, OWASP
   dependency-check). Triage the output with verify-static-analysis.
3. **Manual review** with [references/checklist.md](references/checklist.md):
   trace untrusted input from source to sink. Check the authz on every
   handler. Check secrets handling, crypto, deserialization, file paths, and
   outbound requests (SSRF).
4. **Supply chain**: new dependencies (maintainer, popularity, typosquat
   risk, install scripts), pinned versions, and GitHub Actions pinned to SHAs
   with least-privilege `permissions:`.
5. **Config and infra**: CORS, security headers, TLS, debug flags, default
   credentials, IAM scope, public buckets, and container running as non-root.
6. **Validate each finding**: give a concrete exploit scenario. Rate it with
   the rubric. Map it to a CWE and an OWASP category.
7. **Report** with [templates/security-report.md](templates/security-report.md).
   Never include real secrets in the report; redact them.

## Severity rubric
| Severity | Examples |
|---|---|
| Critical | RCE, auth bypass, secret committed, SQLi on sensitive data |
| High | Stored XSS, IDOR on user data, SSRF to metadata endpoints |
| Medium | Reflected XSS with mitigations, missing rate limiting on login |
| Low | Verbose errors, missing hardening headers |

## Rules
- Do not run exploits against systems you do not own, or against production.
- If a secret is found: report it immediately, recommend rotation (removing
  it from git history is not enough), and do not print it.
- Prefer fixes at the framework level (parameterized queries, output
  encoding, central authz) over one-off patches.

## Definition of done
- [ ] Threat model summary written
- [ ] Automated scanners run (or their absence noted)
- [ ] Every finding has an exploit scenario, CWE, severity, and fix
- [ ] Critical/High findings flagged as merge blockers
