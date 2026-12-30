# Solo repos: when the agent uses the owner's token

GitHub refuses `request-changes` (and `approve`) from the PR author. In a
solo repo the agent usually runs with the owner's token, so it *is* the
author.

- `gh_flow.py review <pr> --event request-changes` then falls back to a
  plain comment that starts with a **Verdict: request changes** banner. The
  output carries `"fallback": true`.
- Treat that comment as blocking, exactly like a requested-changes review:
  `automerge` refuses, and do not ask the human to approve, until the findings
  are fixed and a new review is posted.
