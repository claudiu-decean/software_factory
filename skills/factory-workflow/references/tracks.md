# Other tracks

The Full track is the phase table in SKILL.md. The others reuse its steps.

**Fix track:** build-debugging (reproduce) → `issue --type fix` (or use the
existing bug issue) → `branch <issue#> --type fix` → build-implement-tdd
(regression test first) → `pr` → agent PR review → auto-merge on → human approval.

**Light track:** build-refactoring → issue optional → `branch` → `pr` →
agent PR review → auto-merge on.

**Offline track** (no GitHub, or the user opts out): run the same phases,
but skip steps 2, 6, and 12. Do the review locally (verify-code-review on
the branch diff), then hand off with ship-git-workflow. Record "offline" in
`status.md`.
