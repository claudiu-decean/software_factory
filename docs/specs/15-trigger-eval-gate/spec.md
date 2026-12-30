# Spec 15: Trigger-eval regression gate, honest eval runner, and merge-gate warning

- **Status:** Written by the owner as issue #15; copied here unchanged
- **Approver:** claudiu-decean · **Date:** 2026-12-30
- **Issue:** https://github.com/claudiu-decean/software_factory/issues/15
- **PR:** https://github.com/claudiu-decean/software_factory/pull/16

## Problem
#14 delivered #10, but three gaps remain:
- The trigger-eval gate is a fixed 80% threshold. A noisy model run can fail an unrelated PR, and a real regression that stays above 80% passes.
- The eval runner hides failures: a timed-out probe counts as an ordinary miss, and the table output (used in CI) never shows runner errors. Both were reproduced in the [#14 review](https://github.com/claudiu-decean/software_factory/pull/14#pullrequestreview-6560816376).
- #14 merged with no review, because the `main` ruleset requires 0 approvals, yet `gh_flow.py status` kept reporting "waiting for human approval".

The parallel implementation in #13 (closed as superseded, branch `feat/10-token-budget-review` kept) already has some of this. Port what is better there rather than rewriting it.

## Users and stories
### S1: Trustworthy gate
As a factory maintainer, I want the trigger-eval CI to fail only when a PR makes triggering worse, so that model noise does not block unrelated changes.

**Acceptance criteria**
- AC1.1: Given a PR that changes `skills/` or `evals/`, when `trigger-evals` runs, then it evaluates the base and PR skills in one interleaved run, and fails only if the PR's should-trigger rate drops by more than a tolerance (default 5 points) or its false-trigger rate rises by more than that. Port `--compare-skills-dir` and `--tolerance` from #13's `scripts/trigger_evals.py`.
- AC1.2: Given `trigger_evals.py`, then a `--runs N` option repeats each prompt and reports the mean. The CI model is configurable (#13 defaults to `haiku`; keep `vars.TRIGGER_EVAL_MODEL`).

### S2: Honest runner
As a maintainer reading eval results, I want runner failures reported as failures, so that I do not rewrite a description over an API stall.

**Acceptance criteria**
- AC2.1: Given a probe that hits `--timeout`, then it is reported as an error, not a miss, and a run where most probes errored exits 2.
- AC2.2: Given runner errors, then the table output lists them (skill, prompt, stderr tail).
- AC2.3: Given a CLI that writes a lot to stderr, then a probe never blocks on a full pipe (stderr goes to a file or DEVNULL).

### S3: Visible merge gate
As a repo owner, I want the flow to tell me when nothing requires a human approval, so that "waiting for approval" is never false.

**Acceptance criteria**
- AC3.1: Given a PR whose base branch rules require 0 approvals, when `gh_flow.py pr` or `status` runs, then the output warns that auto-merge will merge without review, and `next` does not say "waiting for human approval".

### S4: Tighter budgets
As an agent tool, I want the stricter limits from #13 and Claude Code's budget documented, so that the listing keeps its headroom.

**Acceptance criteria**
- AC4.1: Given the validator, then it warns above 350 chars for a description (250 for stack skills) and still errors above 500, as in #13's `scripts/validate.py`.
- AC4.2: Given a reference file over 100 lines, then it needs a Contents section (#13's rule).
- AC4.3: Given `docs/compatibility.md`, then it documents Claude Code's listing budget (1% of the context window, 1,536 chars per description), citing https://code.claude.com/docs/en/skills#skill-descriptions-are-cut-short. The Codex facts (0.176.0, `omit_skill_descriptions`) are confirmed against the page text.
- AC4.4: Given the evals README, then it says that built-in skills (`debug`, `code-review`, `simplify`, `verify`) stay visible in probe sessions and compete with factory skills. The validator's message for a near miss that names its own skill says "must name another skill".

## Non-goals
- Changing the `main` ruleset's approval count. That is the owner's call: requiring 1 approval blocks a solo owner's own PRs unless a bypass is added.
