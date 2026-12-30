# Security checklist (OWASP Top 10 aligned)

## A01 Broken access control
- Every endpoint/handler enforces authz server-side (deny by default)
- Object-level checks: user can only access own resources (IDOR)
- No privilege escalation via mass assignment / hidden fields
- CORS restricted to known origins; no wildcard with credentials

## A02 Cryptographic failures
- TLS everywhere; HSTS
- Passwords: argon2id/bcrypt/scrypt, never fast hashes
- No home-made crypto; use vetted libs; random from CSPRNG
- Sensitive data encrypted at rest; keys in a KMS/secret manager

## A03 Injection
- SQL/NoSQL: parameterized queries / ORM; no string concat
- OS command: no shell=True with user input; allowlist args
- Templates: auto-escaping on; no `|safe`/`dangerouslySetInnerHTML` with user data
- LDAP/XPath/headers/log injection (CRLF) considered

## A04 Insecure design
- Rate limiting / lockout on auth and expensive endpoints
- Business logic abuse cases considered (negative amounts, replay)

## A05 Security misconfiguration
- Debug off in prod; no stack traces to clients
- Security headers: CSP, X-Content-Type-Options, frame-ancestors
- Default creds removed; least-privilege IAM; containers non-root

## A06 Vulnerable and outdated components
- Dependency audit clean or triaged; lockfiles committed
- Actions pinned to SHAs; Dependabot enabled

## A07 Identification and authentication failures
- Session tokens: secure, httpOnly, sameSite; rotation on login
- MFA for admin; JWT: verify alg, exp, aud, iss; no `none`

## A08 Software and data integrity failures
- No unsafe deserialization (pickle, Java native, YAML load) of untrusted data
- Signed artifacts / SBOM; CI cannot be modified by untrusted PRs
  (`pull_request_target` misuse)

## A09 Logging and monitoring failures
- Security events logged (login, authz failure, admin actions)
- No secrets/PII in logs

## A10 SSRF
- Outbound URLs from users are allowlisted; block link-local/metadata IPs
- Redirects not followed blindly

## Secrets
- No secrets in code, config, tests, or history (`gitleaks detect`)
- `.env` git-ignored; secrets via env/secret manager

## LLM / agent features (if applicable)
- Prompt injection: untrusted content never grants tool permissions
- Output from models treated as untrusted input
