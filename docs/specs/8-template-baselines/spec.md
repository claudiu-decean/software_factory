# Spec 0006: Current template baselines, verified by real builds in CI

- **Status:** Approved
- **Author:** Claude (factory-workflow) · **Approver:** claudiu-decean · **Date:** 2026-12-30
- **Issue:** https://github.com/claudiu-decean/software_factory/issues/8
- **PR:** <link>

## Problem
The scaffold packs pin outdated toolchains: Go 1.25 is unsupported, Node 22
and ESLint 9 are end-of-life or in maintenance, and Java uses JDK 21 with
JUnit 5. New projects therefore start behind. CI only scaffolds the stacks
and never builds them, so the bumps cannot be verified except for Python
locally.

## Goals
- Every stack pack pins the newest supported toolchain and dev tools.
- CI builds every scaffolded stack for real on each factory PR.

## Non-goals
- New stacks, or changing which tools each stack uses.

## Users and stories
### S1: Current baselines
As a developer creating a project, I want current, supported toolchains, so that I don't start with an upgrade.

**Acceptance criteria**
- AC1.1: Given the go pack, then `go.mod` and the builder image use Go 1.27.
- AC1.2: Given the typescript-node pack, then it targets Node ≥ 24 (CI on 24 and 26), with ESLint 10 plus a typescript-eslint version that supports it, Vitest 4, and a TypeScript version that typescript-eslint supports.
- AC1.3: Given the java-kotlin pack, then it uses JDK 25 (toolchain, CI, images), JUnit 6, and the current Gradle 9.x wrapper.
- AC1.4: Given the python pack, then the CI matrix runs from 3.12 to the newest Python that has wheels for the dev tools, and the images use that version.
- AC1.5: Given any changed image tag or package version, then it exists (checked against its registry before commit), and every action stays SHA-pinned.

### S2: Real template builds in CI
As the factory maintainer, I want CI to build every stack, so that template changes are verified, not assumed.

**Acceptance criteria**
- AC2.1: Given a factory PR, when CI runs, then a `stacks` matrix job scaffolds each of the 6 stacks, installs its toolchain, and runs `make setup lint typecheck test build`, which passes.
- AC2.2: Given the `stacks` job is green, then its checks are required in the `protect-main` ruleset.
