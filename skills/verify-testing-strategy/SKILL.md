---
name: verify-testing-strategy
description: >-
  Designs or audits a project's test strategy: test pyramid balance, coverage
  gaps against requirements, test data and fixtures, contract, integration,
  and end-to-end tests, flaky-test elimination, and mutation testing. Use when
  setting up tests for a project, when coverage is low or tests are slow or
  flaky, before a major release, or when the user says "test plan", "test
  strategy", "coverage", "e2e", or "QA".
license: MIT
metadata:
  phase: verify
  version: 1.0.0
  inputs: [codebase, spec acceptance criteria, coverage report]
  outputs: [test plan, new tests, CI test config]
  next: [build-implement-tdd]
---

# Testing strategy

## Procedure
1. **Inventory** the current tests: counts by level (unit, integration, e2e),
   runtime, flaky history, and coverage (line and branch) per module. Run
   `make test` with coverage enabled.
2. **Map risk.** List the critical paths (money, auth, data integrity, core
   user flows). Check that each has tests at the right level.
3. **Trace requirements.** For a spec, map each AC to its tests. List the
   uncovered ACs.
4. **Target shape** (a guideline, not dogma):
   - Many fast **unit** tests for logic
   - **Integration** tests at real boundaries (DB via containers, HTTP via
     test servers)
   - **Contract** tests for service-to-service APIs
   - A few **e2e** smoke tests for the top user journeys
   - **Property-based** tests for parsers, serializers, and math
   - **Mutation testing** (Stryker, mutmut, PIT, cargo-mutants) on critical
     modules to check test strength
5. **Fix flakiness.** Find flaky tests (rerun N times), fix the root causes,
   and quarantine only with an issue.
6. **CI integration.** Tests run on every PR; coverage is uploaded and
   reported; the e2e suite runs on main or nightly if it is slow. Set a
   coverage *ratchet* (no decrease), not an arbitrary absolute target.
7. **Write the plan** and add the highest-value missing tests first.

## Rules
- Coverage is a signal, not the goal. A test without assertions is worse
  than no test.
- Test data: use factories or builders, never production data. Keep it
  deterministic (seeded).

## Definition of done
- [ ] Risk map and AC-to-test traceability documented
- [ ] Top gaps filled, or tickets created for them
- [ ] Flaky tests fixed or quarantined with owners
- [ ] CI runs tests with coverage reporting and a ratchet
