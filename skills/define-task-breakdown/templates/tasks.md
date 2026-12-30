# Tasks <id>: <title>

Spec: ./spec.md · Design: ./design.md
Verify command (all tasks): `make lint typecheck test`

## T1: <goal>  (covers AC1.1)
- Tests: TC1 (unit), TC2 (integration), from test-plan.md
- [ ] Write failing tests: `<test file>::<test name>` asserting <behavior>
- [ ] Implement in: `<files>`
- [ ] Verify: `<command>` passes
- Depends on: none

## T2 [P]: <goal>  (covers AC1.2)
- [ ] Write failing test: ...
- [ ] Implement in: ...
- [ ] Verify: ...
- Depends on: T1

## Tn: Verify all ACs end-to-end and update docs
- [ ] Run the full verify suite and any e2e tests
- [ ] Update README / CHANGELOG / API docs
