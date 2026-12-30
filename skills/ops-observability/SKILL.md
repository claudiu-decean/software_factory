---
name: ops-observability
description: >-
  Adds or improves observability: structured logging, metrics (RED/USE),
  distributed tracing with OpenTelemetry, health checks, SLIs and SLOs with
  error budgets, dashboards, and actionable alerts that link to runbooks. Use
  when building a new service, before launching a feature, when incidents are
  hard to diagnose, or when the user says "logging", "metrics", "tracing",
  "monitoring", "alerts", "SLO", or "OpenTelemetry".
license: MIT
metadata:
  phase: ops
  version: 1.0.0
  inputs: [service code, critical user journeys]
  outputs: [instrumentation, SLO definitions, dashboards, alerts]
  next: [ops-runbook-authoring]
---

# Observability

## Procedure
1. **Pick the critical user journeys** (login, checkout, API call X). Define
   an SLI for each: availability (good/total requests) and latency (p95 or
   p99 under a threshold).
2. **Set SLOs** (e.g. 99.9% over 28 days) and the resulting error budget.
   Record them in `docs/slo.md`.
3. **Instrument with OpenTelemetry** (vendor-neutral):
   - **Traces**: auto-instrument HTTP, DB, and messaging. Add spans around
     key business operations. Propagate context across services.
   - **Metrics**: RED (Rate, Errors, Duration) per endpoint; USE
     (Utilization, Saturation, Errors) for resources; business counters.
   - **Logs**: structured JSON, with the trace and span ids, a request id,
     and the level. No PII or secrets. Log events, not prose.
4. **Health**: `/livez` (the process is alive) and `/readyz` (dependencies
   are OK). Keep them cheap and unauthenticated, and expose no internals.
5. **Dashboards**: one per service, with the SLOs at the top, then RED,
   then dependencies, then resources.
6. **Alerts**: alert on symptoms (SLO burn rate: fast 2%/1h and slow
   5%/6h), not on causes. Every alert must be actionable, have an owner, and
   link to a runbook. Page only for user impact; everything else is a ticket.
7. **Verify**: generate traffic locally or in staging. See the traces end to
   end, the metrics move, and the logs correlate.

## Rules
- Watch cardinality: never use user ids, emails, or raw URLs as metric labels.
- Sample traces sensibly (head- or tail-based); always keep errors.
- Instrumentation is part of the feature's definition of done.

## Definition of done
- [ ] SLIs/SLOs defined for the critical journeys
- [ ] Traces, metrics, and logs emitted and correlated (trace id in logs)
- [ ] Dashboard and burn-rate alerts with runbook links
