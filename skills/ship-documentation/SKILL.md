---
name: ship-documentation
description: >-
  Writes and updates documentation as code: README, AGENTS.md, API reference,
  architecture docs, how-to guides, CHANGELOG entries, and docstrings,
  following the Diátaxis structure (tutorial, how-to, reference, explanation).
  Use after a feature or behavior change, when docs are missing or stale, or
  when the user says "document", "README", "docs", "changelog", or "API
  docs".
license: MIT
metadata:
  phase: ship
  version: 1.0.0
  inputs: [merged/ready change, spec, design]
  outputs: [updated docs in repo]
  next: [ship-git-workflow]
---

# Documentation

## Procedure
1. **Find what changed** for users, operators, and developers (diff, spec,
   design).
2. **Update every affected surface:**
   - `README.md`: what it is, quickstart (copy-paste runnable), config,
     links
   - `AGENTS.md`: new commands, conventions, boundaries
   - API reference: generated from code (OpenAPI, typedoc, pdoc, godoc,
     rustdoc). Regenerate rather than writing it by hand.
   - `docs/`: how-to guides for tasks, explanations for concepts, runbooks
     (ops-runbook-authoring)
   - `CHANGELOG.md`: usually automated from Conventional Commits; add
     context for breaking changes and migrations
   - Docstrings or comments on public APIs; comments explain *why*, not *what*
3. **Pick the doc type** (Diátaxis): a tutorial teaches, a how-to solves a
   task, a reference describes, and an explanation gives context. Do not mix
   them on one page.
4. **Verify**: run every command and code sample you wrote; check links
   (`lychee` or `markdown-link-check` if available); render Mermaid
   diagrams.

## Style
- Active voice, second person, present tense. Short sentences.
- Lead with the most common task. Put prerequisites first.
- Code blocks have a language tag and work when copy-pasted.
- No marketing language; be specific about limits and requirements.

## Definition of done
- [ ] All affected docs updated; samples executed
- [ ] Breaking changes include migration steps
- [ ] Links valid
