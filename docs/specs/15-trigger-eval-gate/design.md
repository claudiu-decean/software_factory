# Design 15: Trigger-eval regression gate, honest eval runner, and merge-gate warning

- **Spec:** ./spec.md · **Status:** Draft · **Date:** 2026-12-30

## Context
- `scripts/trigger_evals.py` runs 178 prompts (102 should-trigger, 76
  should-not) once each and gates on a fixed 80%.
- `run_case` kills a slow probe from a timer, then ignores return code -9, so
  a timeout looks like a miss. It also kills probes itself once it has its
  answer, so the return code alone cannot tell the two apart.
- `gh_flow.py status` turns an empty `reviewDecision` into
  `REVIEW_REQUIRED`. GitHub returns an empty value when no review is required
  (seen on #11 and #14), so this is the cause of the false "waiting for human
  approval".
- The repo has no `ANTHROPIC_API_KEY` secret, so the `trigger-evals` job
  skips today. Nothing here gates a PR until the owner adds it.
- #13 uses another eval format (`trigger_queries`), so its code is ported by
  hand into the current runner, not cherry-picked.

## Options considered
| Option | Summary | Pros | Cons | Risk | Effort |
|---|---|---|---|---|---|
| A | Keep the fixed threshold, add `--runs` | Smallest change | Still misses regressions above 80%; fails AC1.1 | Low | S |
| B | Compare with a stored baseline file | Half the calls | Model drift between runs looks like a regression; the file goes stale | Medium | M |
| C | Run base and PR skills interleaved in one pool | Drift hits both sides equally; no stored state | Twice the calls | Low | M |

**Decision:** C. AC1.1 requires it, and #13 found that haiku's rates drift
between separate runs.

For S3, the choice is between the ruleset API and `reviewDecision`. We use
both: `reviewDecision` also covers classic branch protection and code owners,
and the rules endpoint gives the approval count.

## Architecture
```mermaid
flowchart LR
  E[PR evals/*.json] --> P[One interleaved probe pool]
  H[PR skills] --> P
  B[Base skills, HEAD^1] --> P
  P --> S[Score each side] --> G{Worse by more than tolerance?}
  G -->|no| Z[exit 0]
  G -->|yes| F[exit 1]
  P -->|most probes errored| R[exit 2]
```

## Interfaces
### `trigger_evals.py`
| Option | Default | Meaning |
|---|---|---|
| `--runs N` | 1 | Repeat each prompt N times; rates are means over all probes |
| `--compare-skills-dir DIR` | none | Also probe the base skills in DIR and gate on the difference |
| `--tolerance X` | 0.05 | Allowed drop in trigger rate, or rise in false-trigger rate |
| `--min-trigger-rate X` | 0.8 without a comparison, off with one | An explicit value always applies |

Exit codes: 0 pass; 1 gate failed; 2 usage error, or more than half of either
side's probes errored. 2 wins over 1.

- Probe order is prompt, then run, then side (PR, base), in one pool.
- Both sides use the PR's evals.
- The gate compares only skills that exist on both sides. A new skill has no
  base rate and would inflate the PR's side. It is still in the PR's project,
  so triggers it steals from other skills count. New skills are listed as
  "new, not gated".
- A skill that loses two prompts' worth of hits (2 x runs probes) also fails
  the gate. Added after review, beyond AC1.1, with the owner's approval: no
  skill has more than 3 of the 102 should-trigger prompts, so a dead skill
  moves the overall rate by under 3 points.
- Under 80% comparable probes exits 2.
- If a probe errors, its counterpart (same prompt and run) is left out of the
  comparison too, so both sides are scored on the same prompts.
- JSON keeps its current keys and adds `runs`, `base`, and `comparison`
  (rates, deltas, tolerance, `new_skills`, per-skill changes). `misses` and
  `false` have one entry per prompt, with `hits` and `runs`.

### `run_case`
Returns `invoked` and `error`. It is an error, not a miss, when no skill
loaded and one of these is true:
- the timer fired (a flag set in the timer callback, not the return code);
- the final `result` event has `is_error: true`, such as an API failure;
- the CLI exited non-zero by itself, or closed stdin before the prompt was
  written.

Stderr goes to a temporary file, so it cannot fill a pipe, and its last 300
characters go into the error. The probe starts in its own process group and
the whole group is killed, so a child holding stdout open cannot hang it.

### `gh_flow.py`
`approval_gate(gh, pr)` reads `reviewDecision` and `baseRefName`, then
`repos/{owner}/{repo}/rules/branches/<base>`, taking the highest
`required_approving_review_count`. Approval is required when
`reviewDecision` is not empty or the count is above 0. (An `APPROVED` PR must
not be reported as merging without review.)

- `pr` calls it after creating the PR and before enabling auto-merge. It
  still enables auto-merge, as the spec asks for a warning only.
- `status` and `pr` add `approval_required` to their JSON, plus `warning`
  when it is false: "base branch requires 0 approvals: auto-merge will merge
  without review".
- `status` reports `review: "NOT_REQUIRED"` instead of a made-up
  `REVIEW_REQUIRED`. `next` says that auto-merge will merge without review
  once checks pass or, if it is off, to ask the owner before enabling it.
  Failing checks, behind-main, and changes-requested hints keep priority.

### `validate.py`
- Warn above 350 characters (250 for `stack-*`); keep the error above 500.
  Every current description is at most 234, so there are no new warnings.
- Error when a reference file is over 100 lines without a `## Contents`
  heading. Only `stack-python-pytorch/references/testing-patterns.md` (131
  lines) needs one.
- An eval whose `expect` is its own skill reports "must name another skill".

### CI workflow
- Check out with `fetch-depth: 2` and extract the base from `HEAD^1`, the
  exact commit the PR was merged onto. (#13 used `base.sha`.)
- Model: `vars.TRIGGER_EVAL_MODEL`, or the CLI's default. Runs:
  `vars.TRIGGER_EVAL_RUNS`, or 2.
- `workflow_dispatch` has no base, so it keeps the 80% threshold.

## Data model
None. No stored baseline.

## Error handling and edge cases
- Below the "more than half" limit, errors are printed and left out of the
  rates; the gate still runs on the rest.
- No comparable probes left: exit 2, never a silent pass.
- The rules call fails (offline, no permission), or the PR cannot be read:
  print a note; unless a review decision or a count shows one is required,
  report `approval_required: null` with a "could not confirm" warning.

## Security
- The workflow stays on `pull_request` with `contents: read`; fork PRs get no
  secret. Same-repo PRs already run their own script with the key, so
  exposure does not change.
- Base skills are only read as prompts; no base script is executed.
- Error text can hold CLI stderr. GitHub masks the key in logs, and output is
  limited to 300 characters per error.

## Observability
The table gains an `ERRORS (n)` block (skill, prompt, stderr tail) and a
base-to-PR line for each skill whose rate changed.

## Test approach
Unit and integration tests with the fake `claude` and fake `gh`; no model
calls. See ./test-plan.md for each criterion. A real CI run needs the API key.

## Rollout and rollback
The job is not a required check, so a bad gate cannot block a merge. Roll
back by reverting the PR. No migration.

## Risks and open questions
- **Cost:** 178 prompts x 2 sides x 2 runs = 712 calls per run, on the CLI's
  default model. Not measured. Setting `TRIGGER_EVAL_RUNS` to 1 halves it,
  with more noise.
- **`haiku` rarely loads a skill in the probe.** A sample on 2026-12-30 (five
  skills, 30 should-trigger probes each) loaded the expected skill in 20% with
  `haiku`, 43% with `haiku` limited to `--tools Skill`, and 63% with the CLI's
  default model. A low base leaves the gate little to lose, so the owner approved
  the CLI's default model for CI.
- **Noise is unmeasured.** The gate trips at a net change of 6 of 102
  should-trigger prompts, or 4 of 76 near misses. If it fails on unchanged
  skills, raise the runs before the tolerance.
- **Owner action:** add the `ANTHROPIC_API_KEY` secret, or the gate never runs.
