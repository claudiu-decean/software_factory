---
name: ship-git-workflow
description: >-
  Local git: commits, rebases, conflicts. Use for commit, rebase or push. Not
  for PRs or merging to main (use factory-github-flow).
license: MIT
metadata:
  phase: ship
  version: 1.0.0
  inputs: finished, verified change
  outputs: commits, branch, pull request
  next: ship-release-management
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
3. Open the PR with **factory-github-flow** (step 3, `pr`). For a small
   chore without an issue, run `gh pr create` with
   [templates/pull_request.md](templates/pull_request.md) as the body; step 4 of
   factory-github-flow (the agent review) still applies.
4. Fill in the verification evidence in the PR body if anything was run by
   hand.
5. Keep PRs under ~400 changed lines. Split them otherwise (stacked PRs are
   fine).

## Review and merge
- The reviewer agent posts its findings on the PR (verify-code-review). A
  **human approves**.
- Address every comment: fix it, or reply with your reasoning. Push, then
  re-request review.
- Never merge locally into `main`, never merge by hand, never use admin bypass, and never disable required
  checks to get a merge through. Watching the PR until it merges, and the
  cleanup after, follow **factory-github-flow** (steps 5 and 6).

## Safety
- Ask before: force-pushing, rewriting published history, deleting
  branches, or merging.
- Conflicts: resolve them by understanding both sides. Run the tests after
  resolving.

## Definition of done
- [ ] Conventional commits; no secrets or junk staged
- [ ] Rebased on main; checks green
- [ ] PR opened through factory-github-flow
- [ ] Review comments addressed; `status` reported to the user
