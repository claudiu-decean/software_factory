# Evals

One file per skill, `evals/<skill>.json`, in the agentskills.io format:

```json
{
  "skill_name": "define-test-plan",
  "trigger_queries": [
    {"query": "Create a test plan mapping each acceptance criterion to tests.", "should_trigger": true},
    {"query": "Our test suite is slow and flaky; audit the overall test strategy.",
     "should_trigger": false, "near_miss_for": "verify-testing-strategy"}
  ],
  "evals": [{"id": 1, "prompt": "...", "expected_output": "...", "assertions": ["..."]}]
}
```

- **trigger_queries:** at least 3 should-trigger queries and near-miss
  should-not-trigger queries. A near miss shares words with this skill but
  belongs to another one (`near_miss_for`); every overlapping trigger phrase
  has a pair (docs/authoring-guide.md, section 2).
- **evals:** the expected behavior once the skill has loaded (output quality),
  checked by hand in at least two tools.

## Trigger evals (automated)
```bash
python3 scripts/trigger_evals.py --bare                  # all skills, haiku, 1 run (about $0.60)
python3 scripts/trigger_evals.py --bare --skills a,b --runs 3 --json report.json
```
It installs the skills into a scratch project, sends each query to
`claude -p` restricted to the Skill tool, and records which skill loads. It
reports the should-trigger rate and the false-trigger rate, and lists every
failure. A query that appears in several files runs once.

- `--bare` (an empty project) measures the descriptions themselves. Without
  it, the scratch project carries the factory's AGENTS.md line, which sends
  most tasks to `factory-workflow` first: realistic, but it hides the
  specific skill.
- The model matters: haiku under-triggers compared with sonnet (40% vs 80%
  on the same subset). Compare runs on the same model, and use `--runs 3`
  before drawing conclusions from small differences.
- CI (`trigger-evals` job) runs it on PRs that touch `skills/` or `evals/`
  when the `ANTHROPIC_API_KEY` secret is set (skipped otherwise). It runs
  each query once, so it allows 8 points of noise: it fails if the trigger
  rate drops more than that below `evals/trigger-baseline.json`, or the
  false-trigger rate rises more than that. The baseline is recorded locally
  with `--runs 3 --write-baseline evals/trigger-baseline.json` after an
  intentional change.
