---
name: factory-github-flow
description: >-
  GitHub issue, branch, PR, review gate, auto-merge. Use when asked to open a
  PR or for a stuck PR. Not for reviews (use verify-code-review).
license: MIT
metadata:
  phase: factory
  version: 1.0.0
  inputs: docs/specs/<id>-<slug>/ (spec.md, tasks.md, test-plan.md), PR number
  outputs: GitHub issue (+ sub-issues), linked branch, PR, agent review, auto-merge, .github-flow.json
  next: define-test-plan, build-implement-tdd, verify-code-review
---

# GitHub flow

Run everything through `scripts/gh_flow.py` (relative to this skill's
folder) from the **repository root**; `--dry-run` previews. State lives in
`docs/specs/<id>/.github-flow.json`; commit it with the spec.

## Prerequisites (check once per repo)
`gh auth status` works, `origin` is on GitHub, and `main` is pushed. Check
the token scope and repo settings in
[references/prerequisites.md](references/prerequisites.md). If `main` needs
0 approvals, nothing waits for a human: warn the user.

## The flow
```
spec approved ─► 1 issue ─► (test plan, tasks) ─► 2 linked branch ─► TDD ─► 3 PR
             ─► 4 agent review posted ─► auto-merge on ─► human approves ─► GitHub merges ─► issue closes
```

### 1. Create the issue (after the spec gate)
```bash
python3 scripts/gh_flow.py issue docs/specs/<id>-<slug> [--type fix] [--mode auto|checklist|sub]
```
- Builds the issue from `spec.md`: problem, user stories, and acceptance
  criteria as `- [ ]` checkboxes. Tasks from `tasks.md`, if present, become
  checkboxes too.
- One issue with a checklist; **sub-issues** when there are more than 5
  tasks or any `[P]` task (`--mode auto`, the default).
- **Safe to re-run** after a failure. Modes, re-runs, issues created before
  tasks, and sub-issue branches: [references/issue-modes.md](references/issue-modes.md).
- Renames the spec folder to `docs/specs/<issue#>-<slug>/` and writes the
  issue URL into `spec.md` and `status.md`. From then on, the issue number is
  the spec id.

### 2. Create the linked branch (before writing code)
```bash
python3 scripts/gh_flow.py branch docs/specs/<n>-<slug>             # check out here
python3 scripts/gh_flow.py branch docs/specs/<n>-<slug> --worktree  # or in its own worktree
python3 scripts/gh_flow.py branch <issue#> --type fix [--worktree]
```
This runs `gh issue develop`, so the branch `feat/<n>-<slug>` shows under the
issue's **Development** panel, and checks it out.

For parallel work or a busy main checkout, add `--worktree`; read
[references/worktrees.md](references/worktrees.md) first.

### 3. Open the PR (verify commands green, branch pushed)
```bash
git push -u origin HEAD
python3 scripts/gh_flow.py pr docs/specs/<n>-<slug> [--scope <area>] [--draft]
```
- Conventional Commit title; the body has a summary, `Closes #<issue>` (and
  sub-issues), the **test-plan table**, and the repo's PR template sections.
- Auto-merge stays **off** until the agent review is posted (step 4). On
  `"approval_required": false` with a `warning`, tell the user at once: the
  agent review is then the only review before the merge.

### 4. Get the agent review (mandatory for every PR)
1. Start a **separate reviewer agent** on the PR (`reviewer` role, with
   verify-code-review); this flow *is* the user's request for it, so do not
   ask again. Your own check does not count. Without subagents use a fresh
   session; if impossible, stop and tell the user.
2. Post its report unedited, with the commit it reviewed:
   ```bash
   python3 scripts/gh_flow.py review <pr> --file review.md --event comment|request-changes --commit <sha>
   ```
   Use `request-changes` for Blocker or Major findings, `comment` otherwise.
   Requested changes block until there is a new commit. If you dispute a
   finding, ask the user.
3. Fix the findings and push. Every push needs a new review, because the
   review counts only for the commit it was posted on. The one exception is
   `gh pr update-branch` while auto-merge is on (step 5).
4. Turn on auto-merge (squash, delete branch):
   ```bash
   python3 scripts/gh_flow.py automerge <pr>
   ```
   It refuses a missing, outdated or change-requesting review, and open
   change requests from a person. It cannot tell *who* wrote the review:
   never post your own check as the agent review. GitHub merges once checks
   and any required approval pass. For a draft PR, run `gh pr ready <pr>` first.

- **Agents never approve.** The script refuses `approve`. Approval is the
  human gate (and GitHub blocks approving your own PR).
- Every review is posted as a comment; [references/solo-repos.md](references/solo-repos.md)
  says why, and what that means in a solo repo.

### 5. Watch until merged, then clean up
```bash
python3 scripts/gh_flow.py status <pr>      # act on its `next` hint
python3 scripts/gh_flow.py cleanup <pr>     # after the merge
```
Read [references/after-the-pr.md](references/after-the-pr.md) for each
`next` hint (behind main, failing checks, conflicts, no approval required)
and what `cleanup` removes. Before you push to a PR with auto-merge on, run
`gh pr merge <pr> --disable-auto`, or GitHub may merge the fix unreviewed.

## Rules
- No merge without a separate agent's review, on any track. Never enable
  auto-merge with `gh pr merge` directly, because that skips the check. Only the
  user can waive the review, by merging that PR themselves.
- Never merge manually, never use admin bypass, and never force-push the PR
  branch once review has started (`--force-with-lease` only before that).
- One spec, one issue, one PR (or one per sub-issue). Do not reuse branches.
- Keep the issue checkboxes truthful. Tick an acceptance criterion only when
  its tests are green.
- If GitHub is unavailable or the user opts out, follow factory-workflow's
  offline track and record that in `status.md`.

## Definition of done
- [ ] Issue exists and is linked in `spec.md` and `status.md`; folder renamed to `<n>-<slug>`
- [ ] Branch created through `gh issue develop` (visible on the issue)
- [ ] PR opened with `Closes #n` and the test plan
- [ ] A separate agent's review of the final commit (an `update-branch`
      rebase aside) is posted, Blocker and Major findings fixed, auto-merge on
- [ ] Human approval requested, or the user told that none is required
- [ ] `status` shows MERGED, or the open blocker is reported to the user
- [ ] After merge, `cleanup` ran: no stale worktree or branch; `main` up to date
