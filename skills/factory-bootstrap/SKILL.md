---
name: factory-bootstrap
description: >-
  Onboards a repo: verified commands, AGENTS.md, stack skills. Use when
  AGENTS.md is missing. Not for new repos (use factory-new-project).
license: MIT
metadata:
  phase: factory
  version: 1.0.0
  inputs: existing repository
  outputs: AGENTS.md, CLAUDE.md, GEMINI.md, optional retrofit files
  next: factory-workflow
---

# Bootstrap an existing repo

## When to use / when not
- Use: existing codebase without `AGENTS.md`, or with a stale one.
- Not: empty directory or brand-new project. Use **factory-new-project**.

## Procedure
1. **Inventory (read-only).** List top-level files; read README, manifests
   (`package.json`, `pyproject.toml`, `go.mod`, `pom.xml`/`build.gradle*`,
   `*.csproj`, `Cargo.toml`), `Makefile`/`justfile`, CI configs, existing
   `AGENTS.md`/`CLAUDE.md`/`.github/copilot-instructions.md`/`GEMINI.md`.
2. **Discover commands.** For each of setup, lint, format, typecheck, test,
   build, run: find the real command and **run it once** to confirm it works.
   Record failures; do not paper over them.
   Then check **stack coverage** for the detected language and main framework:
   `python3 ../meta-stack-skill/scripts/stack_coverage.py --stack <lang> --framework <fw>`.
   If something is `missing`, offer **meta-stack-skill**, which extends the
   factory through a reviewed PR.
   **Tailor the stack skills:** `python3 scripts/stack_tailor.py apply`
   copies only the `stack-*` skills this repo's marker files call for into
   `.claude/skills/` and `.agents/skills/`, and records them in
   `.factory-stacks.json` (commit both). Add `include`/`exclude` there when
   detection misses a stack or finds a false one. Load the tailored skills
   and name them in `AGENTS.md`. Skills added now may only be listed from the
   next session.
3. **Map structure.** Note the main directories, entry points, and where tests
   live. Note generated or vendored paths agents must not edit.
4. **Write `AGENTS.md`** from [templates/AGENTS.md](templates/AGENTS.md).
   Tell the user that it makes an agent review the policy for every PR; remove
   that line if they do not want it.
   Keep it short (aim for under 150 lines), concrete, and command-first. If one
   exists, merge: keep human-written rules, fix wrong commands, and show the
   diff to the user.
5. **Pointers.** Create `CLAUDE.md` and `GEMINI.md` with the single line
   `@AGENTS.md` if they do not exist (if they exist, add the line at the top).
   Optionally create `.github/copilot-instructions.md` with
   "Follow AGENTS.md at the repo root."
6. **Monorepos.** Add a nested `AGENTS.md` in each package whose commands or
   conventions differ. The nearest file wins.
7. **Retrofit gap check (optional, ask first).** Compare against the common
   layer of **factory-new-project** (`../factory-new-project/templates/common/`)
   and list the missing items (CI, CodeQL, dependency review, secret scanning,
   Dependabot, PR template, SECURITY.md, pre-commit). Offer to add them with:
   `python3 ../factory-new-project/scripts/scaffold.py --dest . --stack <stack> --retrofit`
   (retrofit mode never overwrites existing files).

## Rules
- Never overwrite user files without showing a diff and getting consent.
- Commands in `AGENTS.md` must be ones you actually ran successfully, or be
  marked `# unverified`.
- Write boundaries explicitly: "Never edit X", "Ask before Y".

## Definition of done
- [ ] `AGENTS.md` lists working setup/lint/test/build commands
- [ ] Structure map and boundaries filled in
- [ ] CLAUDE.md / GEMINI.md point to AGENTS.md
- [ ] Gap list reported to the user (retrofit only if approved)
- [ ] Stack coverage checked; missing stack skills offered via meta-stack-skill
- [ ] Stack skills tailored (`stack_tailor.py check` exits 0); `.factory-stacks.json` committed
