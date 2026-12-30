---
name: define-architecture-design
description: >-
  Produces a technical design for an approved spec: context, options with
  trade-offs, the chosen approach, interfaces and data model, risks, and a
  rollout plan. Records significant decisions as ADRs. Use after a spec is
  approved, when choosing between technical approaches, introducing a new
  component or dependency, or when the user says "design", "architecture",
  "RFC", "ADR", or "how should we build this".
license: MIT
metadata:
  phase: define
  version: 1.0.0
  inputs: [docs/specs/<id>/spec.md]
  outputs: [docs/specs/<id>/design.md, docs/adr/NNNN-<slug>.md]
  next: [define-task-breakdown]
---

# Architecture and design

## When to use / when not
- Use: new components, cross-module changes, new dependencies, data model or
  public API changes, anything hard to reverse.
- Not: small, local changes that follow existing patterns. Note "design:
  follows existing pattern X" in `status.md` and move on.

## Procedure
1. **Read the spec** and the code it touches. Identify existing patterns to
   reuse. Consistency beats novelty.
2. **List the forces:** requirements, NFRs, constraints, team skills, cost.
3. **Generate 2–3 options** (including "simplest thing that works"). For each
   option: a sketch, pros and cons, risk, effort, and reversibility.
4. **Choose and justify** against the forces. Prefer boring, reversible,
   well-understood technology.
5. **Specify the chosen design** with [templates/design.md](templates/design.md):
   component diagram (Mermaid), interfaces/contracts (API shapes, events,
   schemas), data model and migrations, error handling, security model,
   observability, and the test approach for each acceptance criterion.
6. **Write an ADR** with [templates/adr.md](templates/adr.md) for each
   decision that is significant (hard to reverse, cross-team, new tech).
   Number it sequentially in `docs/adr/`.
7. **Risk review:** failure modes, security (do a STRIDE pass for anything
   that touches auth, data, or external input), migration and rollback.
8. **Gate:** if the change is risky (data loss, security, public API, infra,
   cost), get human approval before planning.

## Rules
- Design to interfaces; keep modules loosely coupled.
- Every new dependency needs a justification (maintenance status, license,
  security posture, size).
- Plan for rollback from day one (feature flags, expand/contract migrations).

## Definition of done
- [ ] `design.md` covers interfaces, data, errors, security, observability,
      and test approach
- [ ] At least two options considered; the choice is justified
- [ ] ADR(s) written for significant decisions
- [ ] Rollout and rollback described
- [ ] Approval recorded if risky
