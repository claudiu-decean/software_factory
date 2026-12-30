---
name: verify-code-review
description: >-
  Reviews a diff or PR for bugs, missing tests, over-engineering, design, and
  readability, ranked by severity with file:line evidence. Use for "review",
  "code review", "LGTM?", or "is this over-engineered?". Not for a security
  review (use verify-security-review).
license: MIT
metadata:
  phase: verify
  version: 1.1.0
  inputs: diff, branch, or PR number
  outputs: review report (templates/review.md) or PR comments
  next: verify-security-review, ship-git-workflow
---

# Code review

## Procedure
1. **Get the diff** (`git diff main...HEAD`, or `gh pr diff <n>`) and the
   intent (PR description, spec, tasks). Review against the intent, not only
   against the code.
2. **Read the surrounding code**, not just the changed hunks: callers,
   callees, and tests.
3. **Check, in this order:**
   1. **Correctness**: logic errors, off-by-one, null or empty handling,
      error paths, concurrency, resource leaks, broken invariants, wrong API
      usage.
   2. **Tests**: does every behavior change have a test? Would the tests
      catch a regression? Are they deterministic?
   3. **Simplicity and scope**: could this be done with less code? Is every
      change needed for the stated intent? Flag:
      - Speculative generality: abstractions, interfaces, plugin points, or
        config options with one user or none; parameters nobody passes.
      - One-off helpers or layers that add indirection without making the
        caller clearer, and wrappers that only forward calls.
      - Defensive code for cases that cannot happen inside a trust
        boundary. Keep validation of external input (see Security).
      - New dependencies where existing code or the stdlib does the job.
      - Unrelated changes mixed in: drive-by refactors, renames,
        reformatting, dead-code churn. Ask for a separate PR.
      - Diff size out of proportion to the intent (ignore generated files
        and lockfiles).

      Each finding proposes the simpler version, usually a deletion.
   4. **Security**: input validation, authz checks, injection, secrets,
      unsafe deserialization. Escalate to verify-security-review if the
      change touches auth, crypto, or external input.
   5. **Design**: fits existing patterns? Right layer? Coupling,
      duplication, naming, public API impact.
   6. **Operability**: logging, metrics, error messages, config, migrations,
      backward compatibility.
   7. **Readability**: clear names, small functions, comments that explain
      *why*.
4. **Verify claims.** For each candidate bug, construct the concrete failing
   input or scenario. If you cannot, downgrade it to a question. Run the
   tests and checks if you can.
5. **Report** with [templates/review.md](templates/review.md), most severe
   first. Check the PR's test-plan table: every AC has green tests, and
   boundary ACs have integration tests.
6. **Post to the PR** (when reviewing a GitHub PR) with
   **factory-github-flow** (step 4, `review`): request changes for any
   Blocker or Major finding. Never approve; the human does.

## Severity rubric
| Level | Meaning | Merge? |
|---|---|---|
| **Blocker** | Bug, data loss, security hole, broken build | No |
| **Major** | Missing tests for changed behavior, likely bug, API break; an unneeded public API, dependency, or unrelated changes that hide the real change | Not until addressed |
| **Minor** | Design or maintainability issue with a clear better option; over-engineering or unneeded changes by default | Author's call |
| **Nit** | Style or naming preference | Optional; label it "nit" |

## Rules
- Be specific: `path/file.ext:42`, what goes wrong, the scenario, and a
  suggested fix.
- Separate facts from opinions. Do not bikeshed style that the formatter or
  linter owns.
- Prefer simple. Do not ask for extra abstraction, flags, or future-proofing
  that the intent does not need; solve today's problem, not a guessed one.
- Acknowledge what is good, briefly.
- Read-only by default. Do not push fixes unless asked.

## Definition of done
- [ ] Every finding has a location, severity, scenario, and fix
- [ ] Unverified concerns are phrased as questions
- [ ] Scope checked: no unneeded changes, or each one flagged
- [ ] Verdict given: approve / approve with nits / request changes
- [ ] Review posted on the PR (or delivered locally on the offline track)
