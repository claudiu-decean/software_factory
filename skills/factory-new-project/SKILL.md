---
name: factory-new-project
description: >-
  Creates a new software project from scratch with industry best practices:
  repo hygiene files, AGENTS.md, pre-commit hooks, uniform Makefile targets,
  GitHub Actions CI (lint, typecheck, test, build), static analysis (CodeQL,
  Semgrep, language linters), supply-chain security (dependency review,
  Dependabot, gitleaks, OpenSSF Scorecard, SBOM), release automation, and
  GitHub repo protections. Supports typescript-node, python, go, java-kotlin,
  dotnet, rust. Use when the user wants a new repo, new service, new library,
  "start a project", "scaffold", or "greenfield".
license: MIT
metadata:
  phase: factory
  version: 1.0.0
  inputs: [project name, type, stack, license, visibility, deploy target]
  outputs: [new repository on disk, optionally on GitHub]
  next: [define-requirements-spec]
---

# New project from scratch

## When to use / when not
- Use: empty directory or no repo yet.
- Not: existing codebase. Use **factory-bootstrap** (it can retrofit the
  same files with `--retrofit`).

## Step 1: Interview (ask, do not assume)
Ask in one batch; offer the recommended default for each:
1. **Name** (kebab-case) and one-line description
2. **Type**: service/API · web app · CLI · library
3. **Stack**: `typescript-node` · `python` · `go` · `java-kotlin` · `dotnet` · `rust`
   (run `python3 scripts/scaffold.py --list-stacks` to show options)
4. **License**: MIT (default) · Apache-2.0 · proprietary
5. **GitHub**: owner/org, visibility (private default), create now? (y/n)
6. **Container**: ship a Docker image? (adds Dockerfile, hadolint, Trivy)
7. **Code owners**: GitHub handle(s) or team for CODEOWNERS
8. **Main framework** (if any): web framework, ORM, or ML framework (e.g.
   fastapi, nextjs, spring-boot, pytorch)

## Step 1b: Stack coverage (before scaffolding)
```bash
python3 ../meta-stack-skill/scripts/stack_coverage.py --stack <stack> [--framework <framework>]
```
- `action: none`: load the detailed skill **stack-<stack>** (and
  **stack-<stack>-<framework>**) and follow it for every later step.
- `missing` is non-empty: run **meta-stack-skill**. It drafts the missing
  skill (and, for a new language, the scaffold pack) in a factory worktree
  and opens a factory PR. Continue this project **with the draft**. After
  the PR merges, the factory is pulled and reinstalled.
- `reinstall_needed`: run `<factory_root>/scripts/install.sh --global`,
  then continue.

## Step 2: Scaffold (deterministic, use the script)
```bash
python3 scripts/scaffold.py \
  --dest <path> --name <name> --description "<desc>" \
  --stack <stack> --license MIT --owner <github-owner> \
  --codeowners "@org/team" [--docker] [--dry-run]
```
The script copies `templates/common/` then `templates/stacks/<stack>/`,
substitutes `{{placeholders}}`, and refuses to overwrite files. Preview first
with `--dry-run`. What gets generated is listed in
[references/what-you-get.md](references/what-you-get.md).

## Step 3: Make it real
1. `cd <path> && git init -b main` (the script does this unless `--no-git`).
2. Follow the stack skill `stack-<stack>` (Project layout and Toolchain
   sections, plus the framework skill if one applies). Create the minimal
   app or library skeleton it describes: one module and one passing test,
   plus one integration test if the project has a boundary.
3. Run `make setup` then `make lint typecheck test build`. Fix until green.
   If a toolchain is missing locally, say so and tell the user how to install it.
4. Install hooks: `pre-commit install` (if pre-commit is available).
5. **Actions are pinned to commit SHAs** in the templates (`@<sha> # vX.Y.Z`).
   If you add or edit workflows, re-pin them with
   `python3 ../ship-ci-cd-pipeline/scripts/pin_actions.py .github/workflows`.
   Dependabot (`github-actions` ecosystem) keeps the pins current.
6. First commit: `chore: scaffold project with software factory`.

## Step 4: GitHub enablement (only with explicit consent)
```bash
scripts/github_setup.sh --repo <owner>/<name> --visibility private [--dry-run]
```
It creates the repo, pushes `main`, enables Dependabot alerts and security
updates, secret scanning and push protection, private vulnerability
reporting, and applies a `main` ruleset (PR required, 1 approval, required
checks, linear history, no force-push or deletion). Requires an
authenticated `gh` CLI (`gh auth status`). Some features need GitHub
Advanced Security on private repos; the script warns instead of failing.

## Step 5: Hand off
Run **define-requirements-spec** for the first feature. Write
`docs/specs/0001-<slug>/` and start the **factory-workflow** Full track.

## Rules
- Prefer the stack's mainstream, maintained tools (listed in the stack
  skill). Do not invent new tooling.
- If the stack skill's "Template baseline vs current" note says the
  scaffold pins an outdated or unsupported version, bump it in the new
  project (and open a factory issue to bump the template).
- Strict by default: type checking strict, warnings as errors in CI, coverage
  reported.
- Least-privilege CI: `permissions: contents: read` at the top level, and
  elevate per job only.
- Everything an agent or CI runs goes through `make <target>`, so the same
  commands work locally, in CI, and for every agent.

## Definition of done
- [ ] Stack coverage checked; stack skill loaded (or meta-stack-skill PR opened and the draft followed)
- [ ] `make setup lint typecheck test build` green locally (or blockers reported)
- [ ] `pre-commit run --all-files` clean (if available)
- [ ] Workflows present: ci, codeql, semgrep, dependency-review, secrets,
      scorecard, sbom, release, pr-title
- [ ] AGENTS.md commands verified; CLAUDE.md/GEMINI.md pointers present
- [ ] (if GitHub) repo created, protections applied, first CI run green
- [ ] Spec for the first feature started
