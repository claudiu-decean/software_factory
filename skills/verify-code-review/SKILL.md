---
name: verify-code-review
description: >-
  Reviews a diff, branch, or pull request for correctness bugs, design
  problems, missing tests, security smells, and readability, and reports
  findings ranked by severity with file:line evidence and concrete fixes. Use
  when asked to review code or a PR, before merging, after implementing a
  task, or when the user says "review", "LGTM?", "check my changes", or
  "code review".
license: MIT
metadata:
  phase: verify
  version: 1.0.0
  inputs: [diff, branch, or PR number]
  outputs: [review report (templates/review.md) or PR comments]
  next: [verify-security-review, ship-git-workflow]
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
   3. **Security**: input validation, authz checks, injection, secrets,
      unsafe deserialization. Escalate to verify-security-review if the
      change touches auth, crypto, or external input.
   4. **Design**: fits existing patterns? Right layer? Coupling,
      duplication, naming, public API impact.
   5. **Operability**: logging, metrics, error messages, config, migrations,
      backward compatibility.
   6. **Readability**: clear names, small functions, comments that explain
      *why*.
4. **Verify claims.** For each candidate bug, construct the concrete failing
   input or scenario. If you cannot, downgrade it to a question. Run the
   tests and checks if you can.
5. **Report** with [templates/review.md](templates/review.md), most severe
   first. Check the PR's test-plan table: every AC has green tests, and
   boundary ACs have integration tests.
6. **Post to the PR** (when reviewing a GitHub PR) with
   **factory-github-flow**:
   `gh_flow.py review <pr> --file review.md --event request-changes` if any
   finding is a Blocker or Major, otherwise `--event comment`. Never approve:
   the human approves, and then auto-merge merges.

## Severity rubric
| Level | Meaning | Merge? |
|---|---|---|
| **Blocker** | Bug, data loss, security hole, broken build | No |
| **Major** | Missing tests for changed behavior, likely bug, API break | Not until addressed |
| **Minor** | Design or maintainability issue with a clear better option | Author's call |
| **Nit** | Style or naming preference | Optional; label it "nit" |

## Rules
- Be specific: `path/file.ext:42`, what goes wrong, the scenario, and a
  suggested fix.
- Separate facts from opinions. Do not bikeshed style that the formatter or
  linter owns.
- Acknowledge what is good, briefly.
- Read-only by default. Do not push fixes unless asked.

## Definition of done
- [ ] Every finding has a location, severity, scenario, and fix
- [ ] Unverified concerns are phrased as questions
- [ ] Verdict given: approve / approve with nits / request changes
- [ ] Review posted on the PR (or delivered locally on the offline track)
