---
name: build-implement-tdd
description: >-
  Implements planned tasks test-first with small green commits. Use when
  writing or changing production code, or to implement a task with TDD.
license: MIT
metadata:
  phase: build
  version: 1.0.0
  inputs: docs/specs/<id>/tasks.md or a clear small request
  outputs: code + tests, small commits, updated tasks.md
  next: verify-security-review, ship-git-workflow
---

# Implement with TDD

## Before you start
1. Read `AGENTS.md` for the commands and conventions. Read the task and the
   relevant ACs.
2. Run the verify command once on a clean tree. If it is already red, stop
   and report it. Do not build on a broken baseline.
3. Create the branch linked to the issue with **factory-github-flow**
   (step 2, `branch`). Offline: `git switch -c feat/<id>-<slug>`.

## The loop (per task)
1. **Red.** Write the test cases the task names in `test-plan.md`, starting
   with the smallest. Run them and **watch them fail for the right reason**
   (an assertion, not an import error). Set their status to `red`.
2. **Green.** Write the simplest code that makes it pass. Do not add
   behavior that no test asks for.
3. **Refactor.** Remove duplication and improve names while the tests stay
   green. Run the tests after each change.
4. **Verify.** Run lint, typecheck, and the full test suite (or the affected
   subset, then the full suite before committing).
5. **Commit.** One logical change per commit, using Conventional Commits:
   `feat(scope): ...`, `test(scope): ...`.
6. **Tick the box** in `tasks.md`, set the test cases to `green` in
   `test-plan.md`, and tick the matching AC in the GitHub issue once all its
   tests are green. Note surprises in `status.md`.

**Hand off.** If you are building a whole spec, continue when all its tasks are
green: the self-verify and docs phases of factory-workflow, then the PR and its
agent review with factory-github-flow (offline: the offline track). If you skip
a step, say which and why. For one delegated task or a small request, stop here:
report, and offer the PR as the next step.

## Integration tests are required at boundaries
A task that touches a database, HTTP API, queue, filesystem, or external
service is done only when its **unit and integration** tests are green.
- Use real dependencies in containers (testcontainers or docker compose),
  the framework's test client for HTTP, and contract or mock servers for
  third-party APIs.
- Mark them so they can run separately (e.g. `pytest -m integration`, a Go
  build tag, a `*.integration.test.ts` pattern). Make sure `make test` (or
  CI) runs them.

## Rules
- Follow the existing patterns in the codebase. Read neighbouring code first.
- Never weaken, skip, or delete a test to make it pass. If a test is wrong,
  say why and fix it in a separate commit.
- Never hardcode values just to satisfy a test ("teaching to the test").
- Handle errors explicitly. Validate input at boundaries. Never log secrets.
- Do not add dependencies without asking (see AGENTS.md boundaries).
  If this change adds or removes a language, framework or dependency manifest, re-run `python3 ../factory-bootstrap/scripts/stack_tailor.py check` (and `apply` on drift).
- If you are stuck after 3 attempts on the same failure, stop, summarize what
  you tried, and switch to **build-debugging** or ask the human.
- Change only what the task needs: no speculative abstractions, flags, or
  drive-by edits. Keep the diff focused; note unrelated improvements as
  follow-ups.

## Test quality checklist
- Tests behavior, not implementation details
- Covers the happy path, edge cases (empty, boundary, invalid), and error paths
- Deterministic: no sleeps, real network, or wall-clock time; inject a clock
  and use fakes
- Fast unit tests; integration tests for boundaries (DB, HTTP)
- Clear names: `test_<unit>_<condition>_<expected>`

## Definition of done
- [ ] Every task in scope is ticked; each AC has passing tests
- [ ] Boundary-touching ACs have green integration tests; `test-plan.md` statuses updated
- [ ] Lint, typecheck, and the full test suite are green (evidence noted)
- [ ] No TODOs, debug prints, or commented-out code left
- [ ] Commits are small and conventional; branch pushed if asked
