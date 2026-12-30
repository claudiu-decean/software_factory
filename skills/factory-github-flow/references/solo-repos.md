# Solo repos: when the agent uses the owner's token

`gh_flow.py review` always posts a plain comment, never a formal GitHub
review verdict:

- GitHub refuses `request-changes` (and `approve`) from the PR author. In a
  solo repo the agent usually runs with the owner's token, so it *is* the
  author.
- With a separate account, only an approval or a dismissal lifts a formal
  `request-changes`, and agents never approve.

With `--event request-changes`, the comment starts with a **Verdict: request
changes** banner. Treat it as blocking: `automerge` refuses, and do not ask
the human to approve, until the findings are fixed and a new review is posted.
