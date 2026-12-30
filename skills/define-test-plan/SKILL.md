---
name: define-test-plan
description: >-
  Turns a spec's acceptance criteria into an explicit test plan
  (test-plan.md): concrete test cases per criterion with ID, level (unit,
  integration, e2e), name, file, and status. Every criterion that crosses a
  boundary (database, HTTP, queue, filesystem, external API) gets at least
  one integration test. Use after a spec is approved and before task
  breakdown or coding, when asked for test cases, or when the user says "test
  plan", "test cases", "what should we test", or "integration tests".
license: MIT
metadata:
  phase: define
  version: 1.0.0
  inputs: [docs/specs/<id>/spec.md, design.md (optional)]
  outputs: [docs/specs/<id>/test-plan.md]
  next: [define-task-breakdown]
---

# Test plan

## When to use / when not
- Use: every Full-track feature, after the spec is approved (and the issue
  exists), before task breakdown.
- Fix track: a single regression test case is enough. Add it to
  `test-plan.md` with level `unit` or `integration`.
- Not: for auditing an existing suite. Use verify-testing-strategy.

## Procedure
1. **List the ACs** from `spec.md` (AC1.1, AC1.2, ...). Read `design.md` for
   the components and boundaries each AC touches.
2. **Derive test cases** for each AC:
   - A happy path, plus the edge and error cases the AC implies (empty,
     limit, invalid input, unauthorized, concurrent, dependency down).
   - **Pick the level:**
     - **unit**: pure logic, with collaborators faked
     - **integration**: real boundary (a DB via containers or testcontainers,
       an HTTP handler through the framework's test client, a queue, the
       filesystem, an external API via a contract or mock server)
     - **e2e**: a top user journey, only for the critical ones
   - **Required:** an AC that touches a boundary has at least one
     **integration** test as well as its unit tests.
3. **Name each test** the way the repo does (look at the existing tests), for
   example `test_<unit>_<condition>_<expected>`. Give the file path where it
   will live.
4. **Cover the non-functional requirements** (performance, security,
   accessibility) with a test case or an explicit manual check.
5. **Write `test-plan.md`** from [templates/test-plan.md](templates/test-plan.md).
   Set every status to `planned`.
6. **Check traceability**: every AC has at least one test case; every test
   case maps to an AC or NFR. List any gaps under Open questions.
7. Hand the test-case IDs to **define-task-breakdown**, so that each task
   names the tests it must turn green.

## Status lifecycle
`planned` → `red` (written, failing for the right reason) → `green`
(passing). build-implement-tdd updates the column. The PR body includes the
table (`gh_flow.py pr`), so reviewers can see the coverage of each AC.

## Definition of done
- [ ] Every AC has at least one test case; boundary ACs have an integration test
- [ ] Each case has an ID, level, name, file, and status
- [ ] NFRs covered by a test or a stated manual check
- [ ] `test-plan.md` committed in the spec folder
