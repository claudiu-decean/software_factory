# Evals

One file per skill, `evals/<skill>.json`:

```json
{
  "skill": "build-debugging",
  "should_trigger": ["three or more prompts that must load this skill"],
  "should_not_trigger": [
    {"prompt": "a near miss another skill owns", "expect": "verify-performance-review"},
    {"prompt": "an unrelated request", "expect": null}
  ],
  "expected_behavior": ["checks a human verifies once the skill has loaded"]
}
```

- Every skill needs at least one **near miss**: a prompt that sounds like
  this skill but belongs to the skill named in `expect`.
- Every pair in [overlaps.json](overlaps.json) is tested from both sides.
  `scripts/validate.py` enforces both rules.

## Measure triggering (Claude Code)
```bash
python3 scripts/trigger_evals.py                      # every skill; one model call per prompt
python3 scripts/trigger_evals.py --skills build-debugging,verify-code-review
```
It runs each prompt with `claude -p` in a throwaway project that holds only
the factory skills, and reports per skill and overall:
- **trigger rate**: should-trigger prompts that loaded the skill;
- **false-trigger rate**: should-not-trigger prompts that loaded it anyway.

It exits 1 when the overall trigger rate is below `--min-trigger-rate`
(default 0.8). CI runs it on pull requests that touch `skills/` or `evals/`,
when the `ANTHROPIC_API_KEY` secret is set (`.github/workflows/trigger-evals.yml`,
not a required check).

If a skill misses, fix its `description` first.

## Other tools (manual)
Codex, Copilot, and Gemini have no equivalent probe yet:
1. Install into a scratch project: `scripts/install.sh --project <dir>`.
2. In a fresh session, send each prompt and check which skill loads
   (`/skills` or the tool UI), then walk the `expected_behavior` checks.
3. Record the results in the PR that changes the skill.
