---
name: factory-github-flow
description: >-
  Runs a feature's GitHub side with gh_flow.py: issue, linked branch or
  worktree, PR, agent review, auto-merge, PR status. Use for "create
  issue", "open a PR", or a stuck PR. Not for writing a review (use
  verify-code-review).
license: MIT
metadata:
  phase: factory
  version: 1.0.0
  inputs: docs/specs/<id>-<slug>/ (spec.md, tasks.md, test-plan.md), PR number
  outputs: GitHub issue (+ sub-issues), linked branch, PR, agent review, auto-merge, .github-flow.json
  next: define-test-plan, build-implement-tdd, verify-code-review
---

# GitHub flow

Everything goes through `scripts/gh_flow.py` (the path is relative to this
skill's folder), so the issue, branch, and PR are created the same way in
every tool. Run it from the **repository root**. Preview any command with
`--dry-run`. The flow state is kept in `docs/specs/<id>/.github-flow.json`;
commit it with the spec.

## Prerequisites (check once per repo)
1. `gh auth status` succeeds. If not, ask the user to run `! gh auth login`.
2. `git remote get-url origin` points to GitHub, and `main` is pushed.
3. If PRs change `.github/workflows/`, the gh login needs the `workflow`
   scope (`gh auth refresh -h github.com -s workflow`). Otherwise GitHub
   rejects `gh pr update-branch` and pushes over HTTPS.
4. Repo settings: auto-merge allowed, plus a `main` ruleset with required
   checks and one approval. `../factory-new-project/scripts/github_setup.sh`
   sets these up. Without the ruleset, or with one that asks for 0
   approvals, nothing waits for a human, so warn the user.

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
- **Mode `auto`** (the default) uses one issue with a checklist. It switches
  to **sub-issues** (a parent issue plus one sub-issue per task, linked
  through the sub-issues API) when there are **more than 5 tasks** or any
  task is marked `[P]`.
- **Safe to re-run.** The state is saved after every GitHub write. If a run
  fails halfway (network, rate limit), run the same command again: it
  resumes the missing sub-issues and links without creating duplicates. Once
  the issue is complete, it refuses to create another one.
- Renames the spec folder to `docs/specs/<issue#>-<slug>/` and writes the
  issue URL into `spec.md` and `status.md`. From then on, the issue number is
  the spec id.
- If tasks do not exist yet, create the issue anyway (checklist mode). Then
  add the task list to the issue body after define-task-breakdown, or rerun
  in `sub` mode on a fresh spec for large work.

### 2. Create the linked branch (before writing code)
```bash
python3 scripts/gh_flow.py branch docs/specs/<n>-<slug>             # check out here
python3 scripts/gh_flow.py branch docs/specs/<n>-<slug> --worktree  # or in its own worktree
python3 scripts/gh_flow.py branch <issue#> --type fix [--worktree]
```
This runs `gh issue develop`, so the branch `feat/<n>-<slug>` shows under the
issue's **Development** panel, and checks it out. In sub-issue mode, either
use one branch for the parent issue (with a PR that closes all sub-issues),
or one branch and PR per sub-issue: `branch <sub#>`.

For parallel work or a busy main checkout, add `--worktree`; read
[references/worktrees.md](references/worktrees.md) first.

### 3. Open the PR (verify commands green, branch pushed)
```bash
git push -u origin HEAD
python3 scripts/gh_flow.py pr docs/specs/<n>-<slug> [--scope <area>] [--draft]
```
- The title is a Conventional Commit (`feat(scope): ...`). The body has a
  summary, `Closes #<issue>` (plus every sub-issue), the **test-plan table**,
  and the remaining sections of the repo's PR template.
- Auto-merge stays **off** until the agent review is posted (step 4). If the
  output has `"approval_required": false` and a `warning`, tell the user at
  once: the agent review is then the only review before the merge.

### 4. Get the agent review (mandatory for every PR)
1. Start a **separate reviewer agent** on the PR (the `reviewer` role, with
   verify-code-review). Using this flow *is* the user's request for that
   agent, so start it without asking again. The author's own check does not
   count. Without subagents, use a fresh session; if that is impossible too,
   stop and tell the user.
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
   It refuses when the review is missing, outdated, or requests changes, and
   when a person's requested changes are open. It cannot tell *who* wrote the
   review, so never post your own check as the agent review.
   GitHub then merges once the checks are green and any approval the base
   branch asks for is in. For a draft PR, run `gh pr ready <pr>` first.

- **Agents never approve.** The script refuses `approve`. Approval is the
  human gate (and GitHub blocks approving your own PR).
- To push after auto-merge is on, first run `gh pr merge <pr> --disable-auto`.
- Every review is posted as a comment; [references/solo-repos.md](references/solo-repos.md)
  says why, and what that means in a solo repo.

### 5. Watch until merged
```bash
python3 scripts/gh_flow.py status <pr>
```
It returns the agent review's state, the review decision, check results, failing checks, the
auto-merge state, and a `next` hint. Act on that hint:
- Behind main: enable auto-merge first if the review is done, then
  `gh pr update-branch <pr> --rebase`. Auto-merge waits for it when the ruleset
  requires up-to-date branches. This update alone needs no new review.
- Failing checks or changes requested: if auto-merge is on, **turn it off
  before you push** (`gh pr merge <pr> --disable-auto`), or GitHub may merge
  the fix unreviewed. Fix, push, then repeat step 4.
- Merge conflict: turn auto-merge off, merge `main` into the branch, push,
  then repeat step 4.
- Waiting: tell the user the PR is ready for their approval.
- No approval required (`warning`): never say it is waiting for approval; say
  that it merges, or can be merged, without human approval.

### 6. Clean up after the merge
```bash
python3 scripts/gh_flow.py cleanup <pr>        # or: cleanup docs/specs/<n>-<slug>
```
It refuses unless the PR is merged. It removes the worktree (refusing if
there are uncommitted changes, unless `--force`), deletes the local branch,
prunes stale remote branches, and fast-forwards `main` if it is checked out.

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
- [ ] A separate reviewer agent's review of the final commit (`update-branch`
      aside) is posted, its Blocker and Major findings are fixed, and auto-merge is enabled
- [ ] The human approval requested, or the
      user told that none is required
- [ ] `status` shows MERGED, or the open blocker is reported to the user
- [ ] After merge, `cleanup` ran: no stale worktree or branch; `main` up to date
