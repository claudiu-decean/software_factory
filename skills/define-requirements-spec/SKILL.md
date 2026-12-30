---
name: define-requirements-spec
description: >-
  Turns an idea, issue, or vague request into a written, testable feature
  specification: problem, users, user stories, acceptance criteria in
  Given/When/Then form, non-goals, constraints, and open questions. Use before
  building any new feature, when requirements are unclear, or when the user
  says "spec", "requirements", "PRD", "user story", or "what should we build".
license: MIT
metadata:
  phase: define
  version: 1.0.0
  inputs: [request text, issue, stakeholder notes]
  outputs: [docs/specs/<id>-<slug>/spec.md]
  next: [factory-github-flow, define-test-plan, define-architecture-design]
---

# Requirements spec

## When to use / when not
- Use: new features, behavior changes, anything with more than one reasonable
  interpretation.
- Not: bug fixes with a clear repro (use build-debugging), or pure refactors.

## Procedure
1. **Understand the why.** Restate the problem in one paragraph. Who has it,
   how often, and what it costs. If you cannot, ask.
2. **Research context (read-only).** Find related code, existing behavior,
   similar features, and constraints (performance, compliance, platforms).
3. **Ask clarifying questions.** Batch at most 5, each with a recommended
   default. Ask only what changes the design or the scope.
4. **Write the spec** from [templates/spec.md](templates/spec.md):
   - User stories: "As a <role>, I want <capability>, so that <outcome>."
   - Acceptance criteria per story: Given/When/Then, observable, and
     automatable. Each one becomes at least one test.
   - Non-goals: explicitly out of scope.
   - Non-functional requirements: performance, security, accessibility,
     observability, each with a number where possible.
   - Open questions: anything unresolved, with an owner.
5. **Self-check** with the rubric below; fix gaps.
6. **Gate: get human approval.** Present a short summary and the open
   questions. Do not proceed to design or code until approved. Record the
   approval in `status.md`.
7. **Create the GitHub issue** with **factory-github-flow**:
   `gh_flow.py issue docs/specs/<id>-<slug>`. The issue number becomes the
   spec id. If GitHub is unavailable, note "offline" in `status.md`.
   Then continue with define-test-plan.

## Rubric (every item must be yes)
- Could a tester write tests from the acceptance criteria alone?
- Is every criterion observable (UI, API response, log, metric)?
- Are edge cases covered (empty, max, invalid, concurrent, unauthorized)?
- Is anything described as *how* (implementation) that belongs in design?
  Move it.
- Are non-goals stated?

## Definition of done
- [ ] `spec.md` written from the template; no TODO placeholders
- [ ] Every story has acceptance criteria in Given/When/Then form
- [ ] Open questions listed with owners
- [ ] Human approval recorded in `status.md`
- [ ] GitHub issue created and linked (or offline noted)
