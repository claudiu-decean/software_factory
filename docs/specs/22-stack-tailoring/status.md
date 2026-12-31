# Status: 0000 tailor stack skills to each project

- **Track:** Full
- **Current phase:** PR
- **Owner:** claudiu-decean / agent: Claude Code
- **Spec:** ./spec.md · **Design:** ./design.md · **Test plan:** ./test-plan.md · **Tasks:** ./tasks.md
- **Issue:** https://github.com/claudiu-decean/software_factory/issues/22
- **Branch:** `feat/22-stack-tailoring`
- **PR:** https://github.com/claudiu-decean/software_factory/pull/23

## Gate log
| Date | Phase | Result | Evidence |
|---|---|---|---|
| 2026-12-31 | Specify | approved by claudiu-decean with the design | spec.md |
| 2026-12-31 | Design | draft; risky (changes every user's global install), approval needed | design.md, ADR-0001 |
| 2026-12-31 | Design | approved by claudiu-decean | chat approval |
| 2026-12-31 | Test plan | 26 test cases, every AC covered | test-plan.md |
| 2026-12-31 | Plan | 10 tasks, each naming its test cases | tasks.md |
| 2026-12-31 | Issue + branch | #22 (checklist mode), `feat/22-stack-tailoring` via gh issue develop | gh_flow.py |
| 2026-12-31 | Build | green | validate 0 errors; sync --check up to date; unittest 173 tests OK |
| 2026-12-31 | Listing | global 7,049 → 5,717 chars; worst project (every stack) 7,049 | validate.py listing line |
| 2026-12-31 | E2E | temp HOME: global install links 0 stack skills; Python+torch repo tailored 2; +go.mod → stack-go added; torch dropped → pytorch removed; edited copy kept | scratchpad run |
| 2026-12-31 | E2E agent | `claude -p` in a repo with a new go.mod: factory-workflow Step 0 ran check (exit 1), apply (+stack-go), check (exit 0); AGENTS.md got the re-check rule | e2e22b.log |

## Decisions
- 2026-12-31: Option B, tailoring script, over a merged router skill, a manual `--stacks` flag, or `paths:` globs (ADR-0001).
- 2026-12-31: Point 2 (`disable-model-invocation`) is out of scope: 4 of the 5 skills are reached by ordinary requests.

- 2026-12-31: Issue in checklist mode (one PR), not sub-issues, although tasks have [P]: one implementer.
- 2026-12-31: The spec's ACs were joined onto single lines so gh_flow.py's issue parser keeps them whole.

- 2026-12-31: PR #23 review (request changes, 2 Major): `check` now exits 1 only for drift `apply` can fix; edited copies are reported for a person. The installer records only tailoring-managed copies, and `.factory-stacks.json` only if it created it. Minors fixed: install fails on a tailoring error, malformed manifest exits 2, symlinked copies handled, global prune reports kept copies, dry run writes nothing, TC25 subtracts interpreter startup. Reviewer's question: `fixtures`, `__fixtures__` and `testdata` are skipped; `examples/` still counts (use `exclude`).
- 2026-12-31: PR #23 review 2 (request changes, 1 Major from the fix commit): stale is now checked before missing, so a refresh rewrites every tool folder. Also: a tracked skill removed from the factory is pruned; copies that differ say they may be an older factory version; uninstall keeps a `.factory-stacks.json` with include/exclude settings; install checks the manifest read.

## Open questions / risks
- Upgrading users lose global stack links until a repo is tailored; the workflow's start-of-task check covers repos that use the factory workflow.
- Skills copied mid-session may only be listed from the next session.

## Follow-ups (out of scope)
- Shorten the remaining descriptions (point 3).
- gh_flow.py issue keeps only the first line of a wrapped AC or story; it could join continuation lines.
- A Python repo with only .py files and no marker is not detected; `include` covers it.
