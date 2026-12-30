---
name: build-debugging
description: >-
  Systematic debugging: reproduce, isolate, form and test hypotheses, find the
  root cause, fix it with a regression test, and verify. Use for bugs,
  failing or flaky tests, crashes, wrong output, performance regressions, or
  when the user says "debug", "why does", "broken", "error", or "doesn't work".
license: MIT
metadata:
  phase: build
  version: 1.0.0
  inputs: [bug report, error message, failing test, logs]
  outputs: [root cause note, regression test, fix]
  next: [verify-code-review]
---

# Debugging

## Procedure
1. **Capture the symptom precisely.** Exact error, stack trace, inputs,
   environment, version or commit, and the expected versus actual result.
2. **Reproduce.** Make the smallest reliable repro, ideally as a failing
   automated test. If you cannot reproduce it, gather more data (logs, a
   trace, a user's steps) before changing code.
3. **Isolate.** Narrow the search space:
   - `git bisect` between a known-good and a known-bad commit
   - Binary-search the input or the code path, and remove components
   - Check recent changes: `git log -p --since=... -- <path>`
4. **Hypothesize, then test.** Write down one hypothesis at a time and the
   observation that would confirm or refute it. Add targeted logging or
   assertions, or use a debugger. Do not change several things at once.
5. **Find the root cause**, not just the trigger. Ask "why" until you reach
   a cause you can fix (5 whys). Check whether the same bug pattern exists
   elsewhere (`grep`).
6. **Fix with a regression test.** The failing test from step 2 must now
   pass. Keep the fix minimal.
7. **Verify** the full suite. Remove temporary logging.
8. **Record** the root cause, the fix, and how it was found in the PR body
   (and in `status.md` if a spec exists).

## Flaky tests
Run the test N times (`--count`, `-p no:randomly`, loop). Common causes are
ordering dependence, shared state, time, concurrency, network, and unseeded
randomness. Fix the cause; quarantine only with an issue link and an owner.

## Rules
- Never "fix" a bug by catching and ignoring the exception.
- Do not guess-and-check more than 3 times. Go back to isolating.
- Read the error message and the docs for the failing API before theorizing.

## Definition of done
- [ ] Root cause stated in one or two sentences
- [ ] Regression test fails before the fix and passes after
- [ ] Full verify suite green; no leftover debug code
- [ ] Similar occurrences checked
