---
name: factory-github-flow
description: >-
  Runs a feature's GitHub side with gh_flow.py: issue, linked branch or
  worktree, PR with auto-merge, posted reviews, PR status. Use for "create
  issue", "open a PR", or a stuck PR. Not for writing a review (use
  verify-code-review).
license: MIT
metadata:
  phase: factory
  version: 1.0.0
  inputs: docs/specs/<id>-<slug>/ (spec.md, tasks.md, test-plan.md), PR number
  outputs: GitHub issue (+ sub-issues), linked branch, PR with auto-merge, PR review, .github-flow.json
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
   approvals, auto-merge would merge without a review, so warn the user.

## The flow
```
spec approved ─► 1 issue ─► (test plan, tasks) ─► 2 linked branch ─► TDD ─► 3 PR + auto-merge
             ─► 4 agent review posted ─► human approves ─► GitHub merges ─► issue closes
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
- Then the script **enables auto-merge** (squash, delete branch). GitHub
  merges when the required checks are green and the approvals the base branch
  asks for are in. **If it asks for none**, the output has
  `"approval_required": false` and a `warning`: tell the user at once, because
  the PR will merge without review. A
  draft PR skips auto-merge; when it is ready, run `gh pr ready <n>` and then
  `gh_flow.py automerge <n>`.

### 4. Post the review (reviewer agent)
```bash
python3 scripts/gh_flow.py review <pr> --file review.md --event comment|request-changes
```
- Use `request-changes` for Blocker or Major findings; use `comment`
  otherwise.
- **Agents never approve.** The script refuses `approve`. Approval is the
  human gate (and GitHub blocks approving your own PR).
- **Solo repos** (the agent is the PR author): the output says
  `"fallback": true`; see [references/solo-repos.md](references/solo-repos.md).

### 5. Watch until merged
```bash
python3 scripts/gh_flow.py status <pr>
```
It returns the review decision, check results, failing checks, the
auto-merge state, and a `next` hint. Act on that hint:
- Behind main: `gh pr update-branch <pr> --rebase`. Auto-merge waits for it
  when the ruleset requires up-to-date branches.
- Failing checks: fix them on the branch and push.
- Changes requested: address the comments, push, and re-request review.
- Waiting: tell the user the PR is ready for their approval.
- No approval required (`warning`): never say it is waiting for approval; say
  that it merges, or can be merged, without review.

### 6. Clean up after the merge
```bash
python3 scripts/gh_flow.py cleanup <pr>        # or: cleanup docs/specs/<n>-<slug>
```
It refuses unless the PR is merged. It removes the worktree (refusing if
there are uncommitted changes, unless `--force`), deletes the local branch,
prunes stale remote branches, and fast-forwards `main` if it is checked out.

## Rules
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
- [ ] PR opened with `Closes #n`, the test plan, and auto-merge enabled (or the reason it is not)
- [ ] Agent review posted to the PR; the human approval requested, or the
      user told that none is required
- [ ] `status` shows MERGED, or the open blocker is reported to the user
- [ ] After merge, `cleanup` ran: no stale worktree or branch; `main` up to date
