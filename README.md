# software_factory

A reusable, tool-agnostic **software factory** for AI coding agents. It
defines one set of skills, agent roles, and commands that take work from idea
to production, and it runs the same way in **Claude Code, OpenAI Codex,
GitHub Copilot, and Google Gemini CLI**.

It covers the whole software lifecycle (SDLC) plus operations, and it can
create new projects with CI, static analysis, and supply-chain security
already configured.

## How it works

```
skills/   ──(as-is: open Agent Skills format)──────────────► .claude/skills/  +  .agents/skills/
agents/   ──scripts/sync.py──► dist/ ──scripts/install.sh──► .claude/agents  .codex/agents  .github/agents  .gemini/agents
commands/ ──scripts/sync.py──► dist/ ──scripts/install.sh──► .claude/commands  .github/prompts  .gemini/commands
```

- **Write once.** Skills use the open `SKILL.md` standard. Instructions use
  `AGENTS.md` (`CLAUDE.md` and `GEMINI.md` are just `@AGENTS.md`).
- **Thin adapters.** `sync.py` renders the agents and commands into each
  tool's native format, including least-privilege tool lists for read-only
  roles.
- **Uniform commands.** Every project exposes
  `make setup lint format typecheck test build audit`. Skills and CI call
  only these targets, which is what keeps everything stack-agnostic.

See [docs/compatibility.md](docs/compatibility.md) for exactly which paths
each tool reads.

## Quickstart

```bash
git clone <this repo> ~/work/repos/software_factory && cd ~/work/repos/software_factory

# Everywhere, for you (symlinks: `git pull` updates all tools)
scripts/install.sh --global --dry-run      # preview
scripts/install.sh --global

# Into one project, for your team (copies you commit)
scripts/install.sh --project ../my-service --tools claude,copilot

# Stack skills (stack-*) are tailored per repo, not installed globally;
# --with-stacks installs all of them as before

# Remove
scripts/uninstall.sh --global
```

Then, in any of the four tools:
- **New project:** `/new-project billing-api python` (on Codex: `$factory-new-project ...`)
- **Feature, end to end on GitHub:** `/feature <idea>`. It goes through spec
  (your approval), GitHub issue, test plan, linked branch, TDD with unit and
  integration tests, PR with `Closes #n`, and a mandatory review by a
  separate agent before auto-merge is turned on. It stops for your PR approval; GitHub then merges and
  closes the issue.
- **Existing repo:** `/bootstrap`, then `/spec <feature>`, `/plan`,
  `/implement`, `/review`, `/secure`, `/ship`
- Or just describe the task. The skill descriptions are written so that
  agents pick the right skill automatically.

**Listing budget.** Every session lists each installed skill and command
with its description. A global install of the factory uses about 4,700
characters (skills plus commands), leaving room for a second pack such as
researcher (about 2,400) under Claude Code's ~8,000-character budget on a
200k context window. `install.sh` prints the combined total of every pack
it finds and warns above 8,000. If you see the warning, install some packs
per project (`--project`), or raise `skillListingBudgetFraction` in Claude
Code's settings, which costs context in every session.

## Skills

| Phase | Skill | Purpose |
|---|---|---|
| Factory | `factory-workflow` | Orchestrator: routes work, enforces gates, keeps state in `docs/specs/<id>/` |
| | `factory-new-project` | Greenfield scaffold: 6 stacks, CI, CodeQL, Semgrep, gitleaks, dependency review, Scorecard, SBOM, release-please, repo protections |
| | `factory-bootstrap` | Onboard an existing repo: verified `AGENTS.md`, gap report, optional retrofit |
| | `factory-github-flow` | Issue from spec (checklist or sub-issues), linked branch, PR, mandatory agent review, then auto-merge, status |
| Define | `define-requirements-spec` | Stories and Given/When/Then acceptance criteria; approval gate |
| | `define-architecture-design` | Options, trade-offs, interfaces, ADRs, rollout and rollback |
| | `define-test-plan` | Test cases per acceptance criterion; integration tests required at boundaries |
| | `define-task-breakdown` | Small, ordered, test-first tasks (`tasks.md`) |
| Build | `build-implement-tdd` | Red, green, refactor, verify, small conventional commits |
| | `build-debugging` | Reproduce, isolate, root cause, regression test |
| | `build-refactoring` | Behavior-preserving, test-protected steps |
| Verify | `verify-code-review` | Severity-ranked findings with evidence |
| | `verify-security-review` | Threat model, OWASP and CWE mapping, scanners |
| | `verify-static-analysis` | Triage CodeQL, Semgrep, and linters; justified suppressions |
| | `verify-testing-strategy` | Pyramid, traceability, flaky tests, coverage ratchet |
| | `verify-performance-review` | Measure, profile, fix, guard against regressions |
| Ship | `ship-git-workflow` | Branches, Conventional Commits, PRs |
| | `ship-documentation` | Docs as code (Diátaxis), changelog |
| | `ship-release-management` | SemVer, release-please, SBOM, rollback |
| | `ship-ci-cd-pipeline` | Hardened GitHub Actions, SHA pinning (`pin_actions.py`) |
| Operate | `ops-incident-response` | Mitigate first, timeline, blameless postmortem |
| | `ops-observability` | OpenTelemetry, SLOs, burn-rate alerts |
| | `ops-dependency-upgrade` | CVE triage, risk-batched upgrades |
| | `ops-database-migration` | Expand/contract, zero downtime |
| | `ops-runbook-authoring` | Runbooks an on-call engineer can follow |
| Stack | `stack-python`, `stack-typescript-node`, `stack-go`, `stack-java-kotlin`, `stack-dotnet`, `stack-rust` | Detailed, source-cited language practice: toolchain, layout, lint and types, unit **and integration** tests, security, dependencies, packaging, CI, observability |
| | `stack-python-pytorch` | PyTorch: wheels per platform, reproducibility, training loop and AMP, checkpointing, model testing in CPU CI, `torch.compile`, DDP/FSDP, safe loading, export |
| Meta | `meta-skill-authoring` | Extend the factory correctly |
| | `meta-stack-skill` | A project needs a stack or framework the factory lacks: draft the skill in a factory worktree, open a reviewed PR, continue with the draft, reinstall after merge |

**Agents:** product-analyst, architect, implementer, reviewer (read-only),
security-auditor (read-only), qa-engineer, tech-writer, release-manager,
sre (read-only).

**Commands:** `/feature`, `/new-project`, `/bootstrap`, `/spec`, `/plan`, `/implement`,
`/review`, `/secure`, `/ship`, `/incident`, `/upgrade-deps`.

The lifecycle diagram and the gates are in [docs/workflow.md](docs/workflow.md).

### Stack skills that grow with your projects
`factory-new-project` and `factory-bootstrap` check whether the chosen stack
and framework are covered:
```bash
python3 skills/meta-stack-skill/scripts/stack_coverage.py --stack python --framework fastapi
```
If a `stack-*` skill is missing, **meta-stack-skill** drafts it in a
worktree of this repo, cites official docs, and opens a PR through the
GitHub flow. The project continues on the draft. Once you approve and the
PR merges, the agent runs `git pull` and tailors the project again.
`install.sh` records where this repo lives in
`~/.software-factory/factory-root`, so skills can find it.

### Stack skills are tailored to each repo
A global install leaves the `stack-*` skills out, so sessions only list the
ones a repo uses. `factory-bootstrap` and `factory-new-project` copy the
matching ones into the repo and record them in `.factory-stacks.json`
(commit both):
```bash
python3 skills/factory-bootstrap/scripts/stack_tailor.py detect --project ../my-service
python3 skills/factory-bootstrap/scripts/stack_tailor.py apply  --project ../my-service
python3 skills/factory-bootstrap/scripts/stack_tailor.py check  --project ../my-service   # exit 1 on drift
```
Detection reads marker files (`pyproject.toml`, `go.mod`, `package.json`,
`Cargo.toml`, `*.csproj`, `pom.xml`, …; `torch` in the dependencies adds the
PyTorch skill), from [stack-markers.json](skills/meta-stack-skill/references/stack-markers.json).
`include` and `exclude` in `.factory-stacks.json` override it. When the
stack changes, `factory-workflow` (at the start of every task and in
Self-verify) and the repo's `AGENTS.md` have the agent run `check`, then
`apply`: missing skills are added, stale ones refreshed, unneeded ones
removed. Copies edited locally are never touched.

## New projects: what you get

`factory-new-project` supports **typescript-node, python, go, java-kotlin,
dotnet, rust**, plus an optional Docker add-on. Every generated repo
includes:

- **Agent instructions:** `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, and Copilot
  instructions
- **Repo policies:** README, CONTRIBUTING, SECURITY, CODE_OF_CONDUCT,
  CHANGELOG, LICENSE, CODEOWNERS, and PR and issue templates
- **Local hooks:** pre-commit with gitleaks, conventional commits,
  actionlint, and `make lint`
- **Stack tooling:** strict linters and type checkers, a test runner with
  an 80% coverage gate, and a dependency audit
- **GitHub Actions** (pinned to commit SHAs, least-privilege permissions):
  ci, CodeQL, Semgrep, dependency review, gitleaks, OpenSSF Scorecard, SBOM,
  release-please, PR-title check, and the container scan (hadolint and
  Trivy)
- **Dependabot** for packages, actions, and Docker
- **`github_setup.sh`**: creates the repo, enables Dependabot, secret
  scanning with push protection, and private vulnerability reporting, and
  adds a `main` ruleset (PR, approval, required checks, linear history, no
  force-push)

The full list is in
[skills/factory-new-project/references/what-you-get.md](skills/factory-new-project/references/what-you-get.md).

## Contributing to the factory

```bash
python3 scripts/validate.py              # frontmatter, naming, links, size, evals, templates
python3 scripts/sync.py                  # regenerate dist/ and commit it
python3 -m unittest discover -s tests    # script tests (fake gh, no network)
```

Read [docs/authoring-guide.md](docs/authoring-guide.md), or ask your agent
to use the `meta-skill-authoring` skill. CI
(`.github/workflows/validate.yml`) validates the repo, scaffolds every stack,
round-trips install and uninstall, and runs actionlint on all the workflows.

## License
MIT
