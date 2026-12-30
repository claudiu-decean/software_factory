# What factory-new-project generates

## Common layer (every stack)
| Path | Purpose |
|---|---|
| `README.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `CHANGELOG.md`, `LICENSE` | Repo docs and policies |
| `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md` | Instructions for every AI agent (one source: AGENTS.md) |
| `.editorconfig`, `.gitattributes`, `.gitignore` | Consistent editors and line endings; ignores |
| `.pre-commit-config.yaml` | Hygiene hooks, gitleaks, conventional commit-msg, actionlint, `make lint` |
| `Makefile` (from stack) | Uniform targets: `setup lint format typecheck test build audit run` |
| `docs/adr/0001-...md`, `docs/specs/`, `docs/runbooks/` | Decisions, factory specs, ops runbooks |
| `.github/CODEOWNERS`, `pull_request_template.md`, `ISSUE_TEMPLATE/*` | Review ownership and templates |
| `.github/dependabot.yml` | Weekly grouped updates: package ecosystem + GitHub Actions (+ docker) |
| `release-please-config.json`, `.release-please-manifest.json` | Release automation config |

## Workflows (`.github/workflows/`)
| Workflow | Trigger | What it enforces | Required check |
|---|---|---|---|
| `ci.yml` | push/PR | lint, typecheck, tests + coverage, build, dependency audit | `ci` |
| `codeql.yml` | push/PR/weekly | CodeQL SAST (security-and-quality queries) | `analyze (<lang>)` |
| `semgrep.yml` | push/PR/weekly | Semgrep SAST (p/default, p/secrets) → code scanning | optional |
| `dependency-review.yml` | PR | Blocks new vulnerable deps (≥ moderate) and AGPL/GPL-3.0 | `dependency-review` |
| `secrets.yml` | push/PR | gitleaks over full history | `gitleaks` |
| `scorecard.yml` | push/weekly | OpenSSF Scorecard (public repos only) | no |
| `sbom.yml` | main/release | SPDX SBOM artifact, attached to releases | no |
| `release.yml` | main | release-please: version bump PR, CHANGELOG, tag, GitHub release | no |
| `pr-title.yml` | PR | Conventional Commit PR titles | `conventional-title` |
| `container.yml` (`--docker`) | push/PR | hadolint, build, Trivy scan (fails on fixable HIGH/CRITICAL) | recommended |

All workflows have `permissions: contents: read` at the top, job-level
elevation, `persist-credentials: false`, timeouts, and concurrency
cancellation. Every third-party action is **pinned to a full commit SHA**
with a version comment. Re-pin after edits with
`../ship-ci-cd-pipeline/scripts/pin_actions.py`.

## GitHub plan notes
- Code scanning upload (CodeQL, Semgrep, and Trivy SARIF), secret scanning,
  and dependency review are free for **public** repos. **Private** repos need
  GitHub Advanced Security (Code Security / Secret Protection).
  Without it, those jobs fail at the upload step. In that case either
  enable GHAS or remove the `upload-sarif` steps and rely on the `--error`
  exit codes.
- Rulesets on private repos need a paid plan (Team or Enterprise).

## Optional: SonarQube Cloud quality gate
Add `.github/workflows/sonar.yml` that uses `SonarSource/sonarqube-scan-action`
with a `SONAR_TOKEN` secret and `sonar-project.properties` (projectKey,
organization, sources, tests, coverage report path). Make the Sonar quality
gate a required check. It is off by default because it needs an external
account.
