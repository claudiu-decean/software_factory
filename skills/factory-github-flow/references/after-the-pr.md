# After the PR: watch, then clean up

## Watch until merged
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

## Clean up after the merge
```bash
python3 scripts/gh_flow.py cleanup <pr>        # or: cleanup docs/specs/<n>-<slug>
```
It refuses unless the PR is merged. It removes the worktree (refusing if
there are uncommitted changes, unless `--force`), deletes the local branch,
prunes stale remote branches, and fast-forwards `main` if it is checked out.
