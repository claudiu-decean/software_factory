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

| Option | Default | Meaning |
|---|---|---|
| `--runs N` | 1 | Probe each prompt N times; rates are means over all probes |
| `--compare-skills-dir DIR` | none | Also probe the base skills in DIR and gate on the difference |
| `--tolerance X` | 0.05 | Allowed drop in trigger rate, or rise in false-trigger rate |
| `--min-trigger-rate X` | 0.8, or none with a base | Overall floor; an explicit value always applies |

To check a change the way CI does:
```bash
mkdir -p /tmp/base && git archive main skills | tar -x -C /tmp/base
python3 scripts/trigger_evals.py --runs 2 --compare-skills-dir /tmp/base/skills
```

**Gate.** Both sides run the same evals, interleaved in one pool, so model
drift affects them alike. Skills that do not exist in the base are listed as
new and not gated. It exits:
- **0** when neither rate got worse by more than the tolerance and no skill
  lost two prompts' worth of hits (4 probes with `--runs 2`);
- **1** when one did, or a `--min-trigger-rate` floor was missed;
- **2** on a usage error or a runner crash, when more than half of a side's
  probes errored, or when under 80% of probes can be compared with the base.

The per-skill rule is there because no skill has enough prompts to move the
overall rate past the tolerance. It does not catch a skill that loses only one
prompt, or one that loaded for fewer than two prompts in the base.

A timeout, an API error, or an early exit is an **error**, not a miss. Errors
are listed with the end of stderr and left out of the rates.

**CI** (`.github/workflows/trigger-evals.yml`, not a required check) runs this
on pull requests that touch `skills/` or `evals/`, when the
`ANTHROPIC_API_KEY` secret is set. The repository variables
`TRIGGER_EVAL_MODEL` (default: the CLI's default model) and
`TRIGGER_EVAL_RUNS` (default 2) tune it. A cheaper model may load skills far
less often, which leaves the gate little to lose. Cost: 178 prompts x 2 sides x 2 runs = 712 model calls.

The probe project holds only the factory's skills (no user skills), but
Claude Code's built-in ones (`debug`, `code-review`, `simplify`, `verify`)
stay visible and compete with them. A miss that reads `-> code-review` is a
real miss, not noise.

If a skill misses, fix its `description` first.

## Measure the handoffs (Claude Code)
```bash
git worktree add /tmp/base main                                  # the "before" side
python3 scripts/handoff_eval.py --root /tmp/base --out /tmp/before.json
python3 scripts/handoff_eval.py --root . --out /tmp/after.json
```
Each run is one conversation in a throwaway repo with a fake `gh`: /plan on an
approved spec, then two short approvals. It counts the runs that create the
issue, branch and PR with `gh_flow.py` and start a reviewer agent. Run it by
hand when you change a command or a handoff step: a run is a full session
(about 1.30 USD). The fake `gh` does not show posted reviews, so no run
reaches the merge.

**Exposure.** The agent runs unattended with an unrestricted shell as your
user. The script removes common token variables from the environment, logs `gh` out, loads no
connectors, and stops if a shell would find the real `gh`. Your files, SSH
keys and network stay reachable, so use a container if that matters. Each run
leaves a session folder in `~/.claude/projects`.

## Other tools (manual)
Codex, Copilot, and Gemini have no equivalent probe yet:
1. Install into a scratch project: `scripts/install.sh --project <dir>`.
2. In a fresh session, send each prompt and check which skill loads
   (`/skills` or the tool UI), then walk the `expected_behavior` checks.
3. Record the results in the PR that changes the skill.
