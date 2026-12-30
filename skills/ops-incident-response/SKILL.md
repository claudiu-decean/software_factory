---
name: ops-incident-response
description: >-
  Guides production incident handling: declare and set severity, assign
  roles, mitigate first (rollback, flag off, scale), communicate status,
  investigate the root cause, and write a blameless postmortem with action
  items. Use during outages, alerts, error spikes, data issues, or security
  incidents, or when the user says "incident", "outage", "prod is down",
  "pager", "SEV", or "postmortem".
license: MIT
metadata:
  phase: ops
  version: 1.0.0
  inputs: [alert, error reports, dashboards, logs]
  outputs: [mitigation, incident timeline, postmortem]
  next: [build-debugging, ops-runbook-authoring]
---

# Incident response

## Severity
| SEV | Impact | Response |
|---|---|---|
| 1 | Full outage, data loss or exposure, security breach | All hands; status page; exec comms |
| 2 | Major feature down or severe degradation for many users | On-call + owner team; regular updates |
| 3 | Minor degradation, workaround exists | Business hours |

## Procedure
1. **Declare.** Open an incident channel or doc. Set the SEV, an Incident
   Commander (IC), and a scribe. Start the timeline (UTC timestamps).
2. **Assess quickly.** What is broken, for whom, since when? Check the
   dashboards, error rates, recent deploys and config changes
   (`gh run list`, the deploy log), and dependency status pages.
3. **Mitigate first, investigate later.** In order of preference: roll back
   the last deploy, turn off the feature flag, fail over, scale up, rate
   limit, or block bad traffic. Every action needs **human approval** in
   production. State the expected effect, then verify it on the metrics.
4. **Communicate.** Post updates every 30 min (SEV1) or 60 min (SEV2): the
   impact, what is known, what is being done, and the next update time.
5. **Resolve.** Confirm recovery on the SLIs. Keep monitoring for one window.
6. **Investigate the root cause** with build-debugging. Preserve the
   evidence (logs, dumps) before it rotates.
7. **Postmortem** within 5 business days, from
   [templates/postmortem.md](templates/postmortem.md). Keep it blameless:
   focus on systems and conditions, not people. Every action item gets an
   owner and a due date.
8. **Follow up**: update the runbooks (ops-runbook-authoring), add alerts
   and tests, and fix the gaps found in detection.

## Rules for agents
- Read-only by default during incidents. Propose commands; a human runs or
  approves anything that changes production.
- Never delete data or logs. Do not "clean up" during an incident.
- Security incidents: involve the security owner, preserve the evidence, and
  rotate credentials. Do not discuss them in public channels.

## Definition of done
- [ ] Service recovered and verified on SLIs
- [ ] Timeline complete; stakeholders informed
- [ ] Postmortem published with owned action items
