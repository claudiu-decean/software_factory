---
name: ship-release-management
description: >-
  Plans and executes releases: semantic versioning, changelog and release
  notes from Conventional Commits (release-please), tagging, artifact build
  and signing, SBOM, staged rollout, and the rollback plan. Use when cutting a
  release, bumping a version, preparing release notes, hotfixing, or when the
  user says "release", "version", "tag", "changelog", "deploy to prod", or
  "hotfix".
license: MIT
metadata:
  phase: ship
  version: 1.0.0
  inputs: [main branch state, merged PRs]
  outputs: [version tag, GitHub release, release notes, deployed artifact]
  next: [ops-observability]
---

# Release management

## Versioning (SemVer 2.0)
- MAJOR: breaking change (`feat!:` or `BREAKING CHANGE:`)
- MINOR: new backward-compatible feature (`feat:`)
- PATCH: backward-compatible fix (`fix:`, `perf:`)
- Pre-releases: `1.4.0-rc.1`. Libraries: never break without a major bump.

## Automated path (default)
Projects scaffolded by the factory use **release-please**
(`.github/workflows/release.yml`): every merge to `main` updates a release
PR with the version bump and CHANGELOG. Merging that PR tags the release and
publishes the GitHub release. Your job is to:
1. Check the release PR: version bump correct? Changelog readable? Breaking
   changes have migration notes?
2. Check that `main` CI is green, security scans are clean, and the SBOM is
   generated.
3. Get approval, then merge the release PR.

## Manual path
1. Choose the version from the commits since the last tag:
   `git log $(git describe --tags --abbrev=0)..HEAD --oneline`.
2. Update the version files and `CHANGELOG.md` using
   [templates/release-notes.md](templates/release-notes.md).
3. `git tag -s vX.Y.Z -m "vX.Y.Z"` (signed if keys are available); push the
   tag after approval.
4. Build artifacts in CI from the tag (never from a laptop). Publish the
   checksums, the SBOM, and provenance (SLSA, `actions/attest-build-provenance`).

## Deploy and rollout
- Use a staged rollout: staging, then canary or a percentage, then full.
  Watch the SLO dashboards (ops-observability) at each step.
- Ship risky features behind feature flags.
- **Rollback plan is mandatory**: the previous artifact version, flag-off
  steps, and how database migrations stay compatible (expand/contract).

## Hotfix
Branch `fix/...` from `main` (or from the release tag if `main` has moved),
use the minimal fix plus a regression test, release a patch version, and
then backport if needed.

## Definition of done
- [ ] Version follows SemVer; changelog and notes reviewed
- [ ] CI and security checks green on the release commit
- [ ] Artifacts built in CI with SBOM and checksums
- [ ] Rollback plan written; rollout monitored
