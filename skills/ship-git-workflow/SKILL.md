---
name: ship-git-workflow
description: >-
  Git and pull request workflow: branch naming, Conventional Commits, keeping
  history clean, rebasing on main, writing PR descriptions from the template,
  responding to review, and merging safely. Use when committing, opening or
  updating a PR, writing commit messages, or resolving conflicts, or when the
  user says "commit", "open a PR", "push", or "merge".
license: MIT
metadata:
  phase: ship
  version: 1.0.0
  inputs: [finished, verified change]
  outputs: [commits, branch, pull request]
  next: [ship-release-management]
---

# Git and PR workflow

## Branches
- Never commit directly to `main`. Branch from an up-to-date `main`:
  `feat/<id>-<slug>`, `fix/<id>-<slug>`, `chore/...`, `docs/...`,
  `refactor/...`.
- Keep branches short-lived (days, not weeks). Rebase on `main` often.

## Commits (Conventional Commits 1.0)
```
<type>(<optional scope>): <imperative summary, ≤72 chars>

<body: what and why, wrapped at 72>

<footer: Refs #123, BREAKING CHANGE: ..., Co-Authored-By: ...>
```
Types: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`,
`build`, `ci`, `chore`, `revert`. A `!` after the type, or a
`BREAKING CHANGE:` footer, marks a major-version change. Release automation
reads these.

Rules:
- One logical change per commit; every commit builds and passes the tests.
- Stage explicitly (`git add <paths>`). Check `git status` and
  `git diff --staged` before committing.
- Never commit secrets, `.env`, credentials, large binaries, or generated
  build output.
- Add any attribution lines that the tool or the user requires.

## Opening a PR
1. `git fetch && git rebase origin/main`, then re-run the verify commands.
2. Push: `git push -u origin <branch>` (never `--force` to shared branches;
   use `--force-with-lease` only on your own branch).
3. Create the PR from [templates/pull_request.md](templates/pull_request.md):
   `gh pr create --title "<conventional title>" --body-file <file>`.
   The title follows Conventional Commits (the PR-title CI check enforces it).
4. Link the issue or spec, and list the verification evidence.
5. Keep PRs under ~400 changed lines. Split them otherwise (stacked PRs are
   fine).

## Review and merge
- Address every comment: fix it, or reply with your reasoning. Re-request
  review.
- Merge only when CI is green and there are the required approvals. Use
  squash-merge (keeps a linear history; the PR title becomes the commit).
- Delete the branch after merging.

## Safety
- Ask before: force-pushing, rewriting published history, deleting
  branches, or merging.
- Conflicts: resolve them by understanding both sides. Run the tests after
  resolving.

## Definition of done
- [ ] Conventional commits; no secrets or junk staged
- [ ] Rebased on main; checks green
- [ ] PR opened with the template filled in and the spec/issue linked
