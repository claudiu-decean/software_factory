---
name: ship-ci-cd-pipeline
description: >-
  Authors, hardens, or repairs CI/CD pipelines (GitHub Actions first): build,
  lint, typecheck, test, and coverage jobs; static analysis (CodeQL, Semgrep);
  dependency review; secret scanning; SBOM; release and deploy workflows;
  caching; matrices; and least-privilege permissions with SHA-pinned actions.
  Use when CI is failing or missing, when adding a pipeline to an existing
  repo, when speeding up builds, or when the user says "CI", "pipeline",
  "GitHub Actions", "workflow", or "deploy pipeline".
license: MIT
metadata:
  phase: ship
  version: 1.0.0
  inputs: [repository, failing run logs]
  outputs: [.github/workflows/*.yml, green runs]
  next: [ship-git-workflow]
---

# CI/CD pipelines

## Reference workflows
The canonical, hardened workflows live in the factory-new-project skill:
`../factory-new-project/templates/common/.github/workflows/` (security and
quality gates) and `../factory-new-project/templates/stacks/<stack>/.github/workflows/ci.yml`
(stack build). Reuse them instead of writing from scratch. For an existing
repo, `python3 ../factory-new-project/scripts/scaffold.py --dest . --stack <stack> --retrofit`
adds only the files that are missing.

## Adding or repairing CI
1. **Discover** the build commands (AGENTS.md / Makefile). CI should call
   `make <target>` so local runs and CI runs match.
2. **Required PR checks**: `ci` (lint, typecheck, test, build),
   `codeql`, `dependency-review`, `secrets` (gitleaks), and `pr-title`.
   Scheduled: Scorecard and CodeQL weekly.
3. **Failing run**: `gh run list --limit 5`, then `gh run view <id> --log-failed`.
   Reproduce locally with the same command. Fix the cause, not the symptom;
   never add `continue-on-error` or skip tests to go green.

## Hardening rules (every workflow)
- Top-level `permissions: contents: read`; grant `security-events: write`,
  `pull-requests: write`, `id-token: write`, and so on only at job level.
- Pin third-party actions to a full commit SHA with a version comment
  (`uses: owner/action@<sha> # v4.2.0`):
  `python3 scripts/pin_actions.py .github/workflows` (stays within the
  current major; `--check` for CI; `--upgrade` crosses majors, so review
  the inputs). Dependabot (`github-actions` ecosystem) keeps them current.
- Never use `pull_request_target` with a checkout of PR code. Never
  interpolate `${{ github.event.* }}` untrusted strings straight into
  `run:`; pass them via `env:`.
- Set `concurrency` to cancel superseded runs per ref. Set `timeout-minutes`
  on every job.
- Secrets live in GitHub Environments with required reviewers for prod. Use
  OIDC for cloud access instead of long-lived keys.
- Cache dependencies with the setup-* action caches; key the cache on the
  lockfile.
- Lint the workflows with `actionlint` (and `zizmor` for security) if
  available.

## CD
- Build once, promote the same artifact: staging, then production.
- Deploy jobs use `environment:` protection rules and run after all checks.
- Run smoke tests after each deploy, with automatic rollback on failure
  where the platform supports it.

## Definition of done
- [ ] Required checks run on PRs and pass
- [ ] Permissions least-privilege; actions pinned; actionlint clean
- [ ] Runtime reasonable (cache hits); no flaky retries hiding failures
- [ ] Branch ruleset requires the checks (see factory-new-project github_setup.sh)
