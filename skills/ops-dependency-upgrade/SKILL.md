---
name: ops-dependency-upgrade
description: >-
  Safely upgrades dependencies and fixes vulnerable packages: audits for
  CVEs, batches upgrades by risk, reads changelogs for breaking changes,
  updates lockfiles, runs the full test suite, and handles Dependabot or
  Renovate PRs. Use for security advisories, outdated dependencies, framework
  or runtime version upgrades, and Dependabot PR backlogs, or when the user
  says "upgrade", "bump", "update dependencies", "CVE", or "vulnerability
  alert".
license: MIT
metadata:
  phase: ops
  version: 1.0.0
  inputs: [lockfiles, audit output, Dependabot PRs]
  outputs: [upgrade PRs grouped by risk]
  next: [verify-code-review]
---

# Dependency upgrades

## Procedure
1. **Audit**: `make audit`, or the ecosystem tool: `npm audit` / `pnpm audit`,
   `pip-audit`, `govulncheck ./...`, `cargo audit`,
   `dotnet list package --vulnerable`, OWASP dependency-check / `gradle dependencyUpdates`.
   List what is outdated: `npm outdated`, `uv pip list --outdated`,
   `go list -m -u all`, `cargo outdated`.
2. **Prioritize**: (1) exploitable CVEs in reachable code, (2) other CVEs,
   (3) end-of-life runtimes and frameworks, (4) majors, (5) minors and patches.
3. **Batch by risk**: patch and minor upgrades together in one PR. Each major
   upgrade gets its own PR. Runtime upgrades (Node, Python, Go, JDK, .NET)
   get their own PR and update CI, Docker, and toolchain files consistently.
4. **For each major**: read the changelog or migration guide. Search the code
   for the deprecated or removed APIs. Apply codemods if they are provided.
5. **Update the lockfile** with the package manager. Never edit lockfiles by
   hand. Commit the manifest and the lockfile together.
6. **Verify**: full `make lint typecheck test build`. For frameworks, also
   run a smoke test of the app.
7. **PR**: `chore(deps): ...` or `fix(deps): ...` for security. List the
   CVEs fixed and any breaking-change notes.

## Dependabot/Renovate backlog
Group by ecosystem. Merge the green patch PRs first. For red PRs, check out
the branch, fix the breakage, and push. Close the PRs that newer ones
supersede.

## Rules
- Do not add new dependencies here; upgrades only.
- Do not suppress an audit finding without proof that it is not reachable,
  and record the justification.
- Check the license of each new transitive dependency if a license policy
  exists.

## Definition of done
- [ ] Audit clean (or remaining findings justified)
- [ ] Majors isolated, with migration notes
- [ ] Lockfiles updated by tooling; full suite green
