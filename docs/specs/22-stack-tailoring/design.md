# Design 0000: tailor stack skills to each project

- **Spec:** ./spec.md · **Status:** Approved · **Date:** 2026-12-31
- **ADR:** [ADR-0001](../../adr/0001-tailor-stack-skills-per-project.md)

## Context
`install.sh` links every folder under `skills/` into `~/.claude/skills` and
`~/.agents/skills` (global) or copies it into a project (`--project`). The 7
`stack-*` skills are always included. Stack knowledge already exists in two
places: factory-bootstrap reads manifests by hand (step 1), and
`meta-stack-skill/scripts/stack_coverage.py` reports whether a named stack is
covered and installed (it already looks in project folders as well as `$HOME`).
Nothing maps marker files to stacks, and nothing compares what a repo has with
what it needs. Factory scripts are stdlib-only, print compact JSON, and must
work through install symlinks (`realpath`).

## Options considered
| Option | Summary | Pros | Cons | Risk | Effort |
|---|---|---|---|---|---|
| A | One `stack-practices` router skill; stacks become `references/<stack>.md` | Smallest listing everywhere; no per-repo files | Loses per-stack triggering; validator, meta-stack-skill and section rules all change; one big folder | Medium | M |
| B | **Tailoring script**: global install skips `stack-*`; `stack_tailor.py` detects the stack and copies matching skills into the repo; agents re-check on stack changes | Repos list only what they use; teammates and cloud sessions get the skills through git; drift is detectable | Copies can go stale (handled by `check`); one more file in each repo | Low | M |
| C | Manual: `install.sh --project --stacks python,go` | Tiny change | No detection, no re-check on stack change (fails S3) | Low | S |
| D | Keep global, add `paths:` globs to stack skills | No copies | Claude Code docs do not say `paths` removes a skill from the listing; Claude Code only | High | S |

**Decision:** B, because it is the only option that meets S3 (detect a stack
change, add missing and remove unneeded skills) while keeping per-stack skills
and the existing validator shape. It reuses stack_coverage.py's aliases and
factory-root lookup, and it is reversible with `--with-stacks`.

## Architecture
```mermaid
flowchart LR
  subgraph Factory repo
    SK[skills/stack-*] --- MK[stack-markers.json]
    TL[factory-bootstrap/scripts/stack_tailor.py]
    CV[meta-stack-skill/scripts/stack_coverage.py]
  end
  subgraph Project repo
    MF[marker files: pyproject.toml, go.mod, ...]
    ST[.factory-stacks.json]
    CS[.claude/skills/stack-*]
    AS[.agents/skills/stack-*]
  end
  BS[factory-bootstrap / factory-new-project] -->|apply| TL
  WF[factory-workflow: task start + Self-verify] -->|check, then apply on drift| TL
  IM[build-implement-tdd / ops-dependency-upgrade / design] -. stack changed .-> WF
  TL -->|reads| MF & MK & SK
  TL -->|writes| ST & CS & AS
  CV -->|installed? counts project copies| CS
```

## Interfaces
### `skills/factory-bootstrap/scripts/stack_tailor.py`
Owner: **factory-bootstrap** (onboarding and re-tailoring a repo). It imports
`ALIASES`, `norm_stack` and `find_root` from the sibling skill's
`stack_coverage.py` (resolved with `realpath`, so it works through symlinks and
in project copies where both skills sit side by side).

```
stack_tailor.py detect [--project DIR]                       -> {"stacks":[{"skill","evidence":[paths]}]}
stack_tailor.py check  [--project DIR]                       -> {"in_sync",bool,"wanted","missing","unneeded","stale","modified","untracked","action"}
stack_tailor.py apply  [--project DIR] [--tools auto|claude,agents] [--prune/--no-prune] [--dry-run]
                                                             -> {"added","updated","removed","kept_modified","manifest"}
```
- Exit codes: `0` in sync or applied; `1` drift (`check` only); `2` usage or
  factory-not-found error.
- `--project` defaults to the git top level of the cwd, else the cwd.
- `--tools auto`: the skill folders that already exist in the repo
  (`.claude/skills`, `.agents/skills`); if neither exists, both. Stored in the
  manifest so later runs reuse it.
- `apply` prunes by default (removes unneeded skills it created, if unmodified);
  `--no-prune` keeps them.
- `action` is one sentence the agent can follow, e.g.
  `"run stack_tailor.py apply: add stack-go; remove stack-python-pytorch"`.

### `skills/meta-stack-skill/references/stack-markers.json` (detection table)
```json
{
  "stack-python":         {"files": ["pyproject.toml", "setup.py", "setup.cfg", "Pipfile", "requirements*.txt"]},
  "stack-python-pytorch": {"requires": "stack-python", "dependency": "torch",
                           "dependency_files": ["pyproject.toml", "requirements*.txt", "setup.cfg", "Pipfile", "environment.yml"]},
  "stack-typescript-node":{"files": ["package.json"]},
  "stack-go":             {"files": ["go.mod"]},
  "stack-java-kotlin":    {"files": ["pom.xml", "build.gradle", "build.gradle.kts", "settings.gradle", "settings.gradle.kts"]},
  "stack-dotnet":         {"files": ["*.csproj", "*.fsproj", "*.sln"]},
  "stack-rust":           {"files": ["Cargo.toml"]}
}
```
- Lives with meta-stack-skill because that skill adds new stacks; the validator
  makes the table and the `stack-*` folders match exactly (AC4.1).
- Dependency match: a whole-word, case-insensitive match of the package name in
  a dependency line (`torch`, `torch>=2`, `"torch"`), not inside other names
  (`torchvision` alone does not match).

### Changed interfaces
- `install.sh --global`: skips `stack-*` unless `--with-stacks`. Before
  placing, it removes the `stack-*` entries of its own global manifest (links it
  created) and prints `pruned <path>`.
- `install.sh --project <dir>`: skips `stack-*`, then runs
  `stack_tailor.py apply --project <dir> --tools <tools>` from the factory
  checkout; `--with-stacks` copies all of them as before.
- `stack_coverage.py`: the `reinstall_needed` advice becomes
  `run <factory_root>/skills/factory-bootstrap/scripts/stack_tailor.py apply`.
  The JSON keys stay the same, so callers keep working.

## Data model
`.factory-stacks.json` at the repo root, committed with the copied skills:
```json
{
  "version": 1,
  "tools": ["claude", "agents"],
  "include": [],
  "exclude": [],
  "skills": {
    "stack-python": {"source_hash": "sha256:…", "evidence": ["pyproject.toml"]}
  }
}
```
- `source_hash`: sha256 over the sorted relative paths and bytes of the skill
  folder at copy time.
- States (revised after the PR #23 review, so `check` exits 1 only for drift
  `apply` can fix): **missing** = wanted, a tool folder lacks it · **stale** =
  tracked, unedited, the factory's hash differs · **unneeded** = not wanted,
  every copy unedited (tracked, or identical to the factory, e.g. an older
  `--project` install) · **untracked** = wanted, not in the manifest (or a
  symlink to the factory), every copy identical to the factory: adopted as
  a real copy. **modified** = some copy edited (or from an older factory
  version), or a symlink elsewhere: never touched, reported for a person, not
  drift. The person sends the edits to the factory, or deletes an unused copy
  (`exclude` alone does not remove it; #24). Skills the factory does not have,
  and excluded skills the tailoring never copied, are ignored.
- `wanted = (detected ∪ include ∪ requires-closure) − exclude`.
- No migration of existing data: a repo without the file is treated as empty.

## Error handling and edge cases
- Factory not found: exit 2 with the stack_coverage message (`set SOFTWARE_FACTORY_ROOT`).
- Detected stack with no factory skill (e.g. `mix.exs` is not in the table):
  not reported here; bootstrap still runs `stack_coverage.py` for the declared
  stack, which routes gaps to meta-stack-skill.
- Monorepo: markers are searched to depth 4 below the repo root, skipping
  hidden folders (`.git`, `.venv`, the tailored skill folders), `node_modules`,
  `venv`, `vendor`, `dist`, `build`, `target`, and test data (`fixtures`,
  `__fixtures__`, `testdata`); every stack found is wanted. An `examples/`
  project still counts; `exclude` handles it.
- `.factory-stacks.json` of the wrong shape (tools outside `claude`/`agents`,
  non-object skill records, non-list include/exclude) is a usage error (exit 2).
- `install.sh --project` records in its uninstall manifest only the copies the
  tailoring manages, and `.factory-stacks.json` only if it created it; a
  tailoring failure makes the install exit 1.
- A `package.json` used only for tooling (e.g. husky in a Python repo) gives a
  false positive: `exclude` handles it, and `evidence` makes it visible.
- Symlinked markers that point outside the repo are ignored.
- A modified copy is never overwritten or removed; it is reported in
  `kept_modified`, following meta-stack-skill's "never edit installed copies"
  rule (send fixes to the factory).

## Security
- No network and no subprocess except `git rev-parse --show-toplevel`.
- Writes only under `<project>/.claude/skills/stack-*`, `<project>/.agents/skills/stack-*`
  and `.factory-stacks.json`; skill names are checked against `^stack-[a-z0-9-]+$`
  before any path is built, so a crafted manifest cannot escape the repo.
- Deletes only folders listed in the manifest whose hash still matches.
- STRIDE: tampering with `.factory-stacks.json` can at worst add or keep factory
  stack skills (content comes from the factory, not the manifest); no
  credentials, no external input beyond local files.

## Observability
- One JSON line per command (as stack_coverage.py does); `check` output fits in
  an agent's context in a few hundred characters.
- factory-workflow records tailoring changes in the feature's `status.md`
  Decisions ("tailoring: +stack-go, −stack-python-pytorch").

## Test approach
| Acceptance criterion | Test level | Notes |
|---|---|---|
| AC1.1, AC1.2, AC1.3 | integration | run install.sh in a temp `$HOME` and temp project (pattern in tests/test_portability.py) |
| AC2.1, AC2.2 | unit | temp repos with marker files, vendored folders, torch vs torchvision |
| AC2.3, AC2.4 | unit | fake factory (as tests/test_stack_coverage.py), manifest contents, include/exclude |
| AC2.5, AC3.4, AC3.5, AC3.6 | doc test | grep the skills and AGENTS.md templates for the check command (as test_review_simplicity.py) |
| AC3.1, AC3.2, AC3.3 | unit + integration | add `go.mod`, remove torch, edit a copy; check exit codes and that a modified copy survives |
| AC4.1 | unit | validator rejects a stack skill missing from the table, and a table entry with no skill |
| AC4.2 | unit | extend tests/test_stack_coverage.py |
| AC4.3 | unit | extend tests/test_listing_budget.py |

## Rollout and rollback
1. Merge; users run `git pull && scripts/install.sh --global`. That prunes the
   global stack links and prints them.
2. Repos onboarded earlier have no tailored skills yet: factory-workflow's
   start-of-task `check` reports them `missing` and runs `apply`. Repos that used
   `install.sh --project` have untracked copies, which `apply` adopts.
3. Rollback: `scripts/install.sh --global --with-stacks` restores the global
   links; tailored copies are plain committed files and can be deleted with git.

## Risks and open questions
- **Changes every user's default** (global stack skills disappear). Mitigated by
  the pruned-path report, the workflow's start-of-task check, and `--with-stacks`.
  This is why the design gate asks for approval.
- New skills copied mid-session may not be listed until the next session in
  some tools; bootstrap says so when it adds skills.
- Detection of frameworks other than PyTorch: only the table entries exist
  today; meta-stack-skill adds entries with each new framework skill.
- Copilot lists `.claude/skills` and `.agents/skills` both; `--tools auto` keeps
  to the folders the repo already uses.
