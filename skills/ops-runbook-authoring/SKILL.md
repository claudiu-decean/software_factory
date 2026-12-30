---
name: ops-runbook-authoring
description: >-
  Writes operational runbooks that an on-call engineer, or an agent, can
  follow under stress: symptoms, impact, diagnosis commands, mitigation steps
  with expected results, escalation, and verification. Use for new alerts,
  services, or recurring operational tasks, after incidents, or when the user
  says "runbook", "playbook", "SOP", or "on-call docs".
license: MIT
metadata:
  phase: ops
  version: 1.0.0
  inputs: [alert definition, service architecture, incident learnings]
  outputs: [docs/runbooks/<alert-or-task>.md]
  next: [ops-observability]
---

# Runbook authoring

## Procedure
1. **One runbook per alert or task.** Name it after the alert
   (`docs/runbooks/high-error-rate-api.md`). The alert links to it.
2. Use [templates/runbook.md](templates/runbook.md). Write it for someone
   paged at 3 a.m. who does not know the system.
3. **Use copy-pasteable commands** with placeholders in `<ANGLE_BRACKETS>`,
   and say what output to expect.
4. **Order the steps by safety**: read-only diagnosis first, then safe
   mitigations (rollback, flag off), then risky actions (marked ⚠ and
   requiring approval).
5. **Test it**: walk through it in staging, or during a game day. Fix every
   step that is unclear.
6. **Keep it current**: review it after each incident that used it, and add
   a "Last verified" date.
7. **Automate the toil**: steps that always run the same way become scripts.
   Link the script from the runbook.

## Definition of done
- [ ] Linked from the alert; every command tested
- [ ] Diagnosis is read-only; risky steps marked with approval required
- [ ] Escalation path and "Last verified" date present
