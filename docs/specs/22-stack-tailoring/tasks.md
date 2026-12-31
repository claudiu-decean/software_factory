# Tasks 0000: tailor stack skills to each project

Spec: ./spec.md · Design: ./design.md · ADR: ../../adr/0001-tailor-stack-skills-per-project.md
Verify command (all tasks): `python3 scripts/validate.py && python3 scripts/sync.py --check && python3 -m unittest discover -s tests`

Test-case IDs come from ./test-plan.md.

Order: the detection table and the tailoring script come first (everything
else calls them). Inside the script, the removal logic comes before any
caller, because deleting files is the riskiest part.

## T1: Detection table and validator rule  (covers AC4.1)
- Tests: TC1 (validator rejects a `stack-*` skill with no table entry), TC2 (rejects a table entry with no skill, and a `requires` that names no skill)
- [ ] Write failing tests: `tests/test_stack_tailor.py::MarkersTableTest`
- [ ] Implement in: `skills/meta-stack-skill/references/stack-markers.json`, `scripts/validate.py`
- [ ] Verify: the verify command passes (the real table matches the 7 skills)
- Depends on: none

## T2: `stack_tailor.py detect`  (covers AC2.1, AC2.2)
- Tests: TC3 (each marker maps to its skill, with evidence paths), TC4 (vendored and build folders, tailored skill folders and outside-repo symlinks are skipped; depth limit 4), TC5 (`torch` in pyproject or requirements adds `stack-python-pytorch` plus `stack-python`; `torchvision` alone does not), TC6 (monorepo with Python and Go reports both), TC26 (works through a symlinked install)
- [ ] Write failing tests: `tests/test_stack_tailor.py::DetectTest`
- [ ] Implement in: `skills/factory-bootstrap/scripts/stack_tailor.py` (imports aliases and `find_root` from `../meta-stack-skill/scripts/stack_coverage.py` via realpath)
- [ ] Verify: the verify command passes; `stack_tailor.py detect --project .` on the factory itself prints `[]` or only real stacks
- Depends on: T1

## T3: `apply` (add) and `.factory-stacks.json`  (covers AC2.3, AC2.4)
- Tests: TC7 (copies wanted skills into `.claude/skills` and `.agents/skills`; manifest records `source_hash` and `evidence`), TC8 (`--tools auto` uses the folders that exist, or both; the choice is stored), TC9 (`include` adds and `exclude` removes from the wanted set; a framework pulls in its language), TC10 (`--dry-run` writes nothing; skill names failing `^stack-[a-z0-9-]+$` are refused)
- [ ] Write failing tests: `tests/test_stack_tailor.py::ApplyTest` with a fake factory (pattern from tests/test_stack_coverage.py)
- [ ] Implement in: `skills/factory-bootstrap/scripts/stack_tailor.py`
- [ ] Verify: the verify command passes
- Depends on: T2

## T4: `check`, drift states, update and safe removal  (covers AC3.1, AC3.2, AC3.3)
- Tests: TC11 (`check` exit 0 in sync and 1 on drift; one JSON line with `missing`, `unneeded`, `stale`, `modified`, `untracked`, `action`), TC12 (adding `go.mod` makes `stack-go` missing; dropping torch makes `stack-python-pytorch` unneeded), TC13 (`apply` refreshes a stale copy and removes an unneeded one it created), TC14 (a locally edited copy is kept and reported in `kept_modified`, never overwritten or removed; `--no-prune` keeps unneeded copies), TC15 (an untracked copy identical to the factory's is adopted; a differing one is reported, not touched), TC25 (`check` on a 10k-file repo takes under 1 s)
- [ ] Write failing tests: `tests/test_stack_tailor.py::CheckTest`, `::DriftApplyTest`
- [ ] Implement in: `skills/factory-bootstrap/scripts/stack_tailor.py`
- [ ] Verify: the verify command passes
- Depends on: T3

## T5 [P]: Installer: global skips and prunes stack skills; project tailors  (covers AC1.1, AC1.2, AC1.3)
- Tests: TC16 (`--global` in a temp `$HOME` links no `stack-*`; `--with-stacks` links all 7), TC17 (a manifest from an older global install has its `stack-*` links removed and printed as `pruned`; other entries untouched), TC18 (`--project` on a temp Python repo copies only `stack-python` and writes `.factory-stacks.json`; `uninstall.sh --project` still removes what install placed)
- [ ] Write failing tests: `tests/test_portability.py` (or a new `tests/test_install_stacks.py`)
- [ ] Implement in: `scripts/install.sh` (bash 3.2), `scripts/uninstall.sh` if the manifest format needs it
- [ ] Verify: the verify command passes; `scripts/install.sh --global --dry-run` lists no `stack-*` links
- Depends on: T3

## T6 [P]: stack_coverage.py advice  (covers AC4.2)
- Tests: TC19 (a project copy counts as installed; an uninstalled skill's `action` says `stack_tailor.py apply`; JSON keys unchanged)
- [ ] Write failing tests: extend `tests/test_stack_coverage.py`
- [ ] Implement in: `skills/meta-stack-skill/scripts/stack_coverage.py`
- [ ] Verify: the verify command passes
- Depends on: T3

## T7 [P]: Listing budget: global and worst-case project  (covers AC4.3)
- Tests: TC20 (global listing = non-stack skills ≤ 8,000; worst project = global + the largest stack set a single repo can get ≤ 8,000; a fake oversized stack set fails)
- [ ] Write failing tests: extend `tests/test_listing_budget.py`
- [ ] Implement in: `scripts/validate.py` (`listing_errors` gains the two totals)
- [ ] Verify: the verify command passes; the validator prints both totals
- Depends on: T1

## T8: Skills and templates tell agents when to tailor and re-check  (covers AC2.5, AC3.4, AC3.5, AC3.6)
- Tests: TC21 (factory-bootstrap and factory-new-project run `stack_tailor.py apply` and reference the tailored skills in AGENTS.md), TC22 (factory-workflow runs `check` at task start and in Self-verify when a marker or manifest is in the diff, then `apply` and records the change in status.md), TC23 (both AGENTS.md templates carry the "after a stack change, run check" rule), TC24 (build-implement-tdd, ops-dependency-upgrade and define-architecture-design each have the one-line re-check rule; meta-stack-skill adds a `stack-markers.json` entry and tailors the project after merge instead of a global reinstall)
- [ ] Write failing tests: `tests/test_stack_tailor.py::SkillTextTest` (content checks, as tests/test_review_simplicity.py)
- [ ] Implement in: `skills/factory-bootstrap/SKILL.md`, `skills/factory-new-project/SKILL.md`, `skills/factory-workflow/SKILL.md`, `skills/factory-bootstrap/templates/AGENTS.md`, `skills/factory-new-project/templates/common/AGENTS.md`, `skills/build-implement-tdd/SKILL.md`, `skills/ops-dependency-upgrade/SKILL.md`, `skills/define-architecture-design/SKILL.md`, `skills/meta-stack-skill/SKILL.md`; then `python3 scripts/sync.py`
- [ ] Verify: the verify command passes; context-budget test still green; descriptions unchanged (no trigger-eval rerun needed unless one changes)
- Depends on: T4

## T9: Docs  (enabling: README, workflow, compatibility)
- [ ] README: install section (global has no stack skills; `--with-stacks`), stack section (tailoring, `check`, `.factory-stacks.json`)
- [ ] `docs/workflow.md`: self-extension diagram gains detect → tailor → re-check
- [ ] `docs/compatibility.md`: listing numbers and where stack skills live per tool
- [ ] ADR-0001 status → Accepted when the PR is approved
- [ ] Verify: the verify command passes
- Depends on: T5, T8

## T10: Verify all ACs end-to-end and update docs
- [ ] Run the full verify suite
- [ ] Temp `$HOME`: `install.sh --global` (no stack links, old ones pruned), then a temp Python+torch repo: `install.sh --project` → `stack-python`, `stack-python-pytorch`; add `go.mod` → `check` exits 1 with `stack-go` missing → `apply` → in sync; remove torch → pytorch removed; edit a copy → kept
- [ ] One `claude -p` session in the temp repo with factory-workflow: confirm it runs `check` at task start and applies the drift
- [ ] Measure the listing before and after (global and worst project) and record it in status.md
- [ ] Every test case in test-plan.md is green; status.md gate log updated
