# Runbook: <alert or task name>

- **Service:** <name> · **Owner:** <team> · **Last verified:** YYYY-MM-DD
- **Alert:** <alert name / link> · **Dashboard:** <link>

## Symptoms
<what the alert / user sees>

## Impact
<who is affected and how badly; SEV guidance>

## Diagnosis (read-only)
1. Check <dashboard> for <signal>. Expected: ...
2. `kubectl -n <ns> get pods -l app=<app>`: look for CrashLoopBackOff
3. Recent deploys: `gh run list --workflow deploy --limit 5`

## Mitigation
1. **Rollback** (safe): `<command>`: expected: error rate drops within 5 min
2. **Disable flag** `<flag>` (safe): ...
3. ⚠ **Scale DB / failover** (requires approval): ...

## Verification
<how to confirm recovery (SLI back to normal for N minutes)>

## Escalation
<who to page next, channels>

## References
- Architecture: ... · Past incidents: ...
