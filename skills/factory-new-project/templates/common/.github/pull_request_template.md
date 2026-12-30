## Summary
<what and why>

Closes #<issue> · Spec: docs/specs/<id>/spec.md

## Test plan
| ID | AC | Level | Test | Status |
|---|---|---|---|---|
| TC1 | AC1.1 | unit | <test name> | green |
| TC2 | AC1.1 | integration | <test name> | green |

## Verification
- [ ] `make lint typecheck test build` green
- [ ] Unit and integration tests from the test plan are green
- [ ] Manual check: <steps/screenshots>

## Risk and rollback
- Risk: low | medium | high: <why>
- Rollback: <revert / flag off / migration down>

## Checklist
- [ ] Docs / CHANGELOG impact considered
- [ ] No secrets, debug code, or unrelated changes
- [ ] Security impact considered (auth, input, data)
