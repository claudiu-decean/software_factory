# Spec 0001: GitHub-native feature flow

- **Status:** Approved
- **Author:** Claude (factory-workflow) · **Approver:** claudiu-decean (approved in chat, 2026-12-30) · **Date:** 2026-12-30
- **Issue:** https://github.com/claudiu-decean/software_factory/issues/2
- **PR:** <link>

## Problem
The factory took work from requirements to PR, but its GitHub links were
missing. Nothing created an issue, branches were not linked to issues, test
cases were implicit, integration tests were optional, and reviews never
reached the PR, so the human could not see or gate the work where they
actually approve it.

## Goals
- One repeatable flow in every agent tool: requirements → issue → test cases → linked branch → unit and integration tests → PR → PR review → merge.
- Human gates at the spec and at PR approval; merging is automated and safe.

## Non-goals
- GitHub Projects boards or milestones.
- Non-GitHub forges (GitLab, Bitbucket).

## Users and stories
### S1: Issue from spec
As a developer, I want an approved spec to become a GitHub issue automatically, so that the work is tracked where my team looks.

**Acceptance criteria**
- AC1.1: Given an approved spec with acceptance criteria, when `gh_flow.py issue` runs, then an issue is created with every criterion as a checkbox and the spec folder is renamed to `<issue#>-<slug>` with the issue link recorded.
- AC1.2: Given more than 5 tasks or any `[P]` task, when the issue is created, then one sub-issue per task is created and linked to the parent through the sub-issues API.
- AC1.3: Given a spec without acceptance criteria, when `issue` runs, then it fails with a clear error and creates nothing.

### S2: Linked branch
As a developer, I want the work branch linked to its issue, so that GitHub shows the development progress on the issue.

**Acceptance criteria**
- AC2.1: Given an issue, when `gh_flow.py branch` runs, then `gh issue develop` creates and checks out `<type>/<n>-<slug>` from main.

### S3: Explicit test plan
As a reviewer, I want test cases planned per acceptance criterion, with integration tests at boundaries, so that coverage is visible before and after coding.

**Acceptance criteria**
- AC3.1: Given an approved spec, when define-test-plan runs, then `test-plan.md` lists test cases per AC, and every AC that touches a boundary has an integration test.

### S4: PR, review, and merge
As a maintainer, I want the PR to close the issue, carry the test plan, receive the agent review, and merge automatically only after my approval and green checks.

**Acceptance criteria**
- AC4.1: Given an issue and spec, when `gh_flow.py pr` runs, then a PR with a Conventional Commit title, `Closes #n` (plus sub-issues), and the test-plan table is created, and auto-merge (squash) is enabled unless it is a draft or `--no-auto-merge` is passed.
- AC4.2: Given a review report, when `gh_flow.py review` runs, then it is posted as `comment` or `request-changes`, and `approve` is refused.
- AC4.3: Given a PR, when `gh_flow.py status` runs, then it reports the review decision, failing checks, the auto-merge state, and the next action.
- AC4.4: Given `--dry-run` on any command, then no `gh` call is made and nothing on disk changes.

## Non-functional requirements
| Area | Requirement |
|---|---|
| Portability | Stdlib-only Python 3.9; works from Claude Code, Codex, Copilot, Gemini |
| Safety | Agents never approve or manually merge; auto-merge is relied on only with branch protection |
| Testability | All gh interactions covered by tests without network |

## Open questions
| # | Question | Owner | Due |
|---|---|---|---|
| 1 | Solo repos cannot self-approve: use 0 required approvals plus approval in chat (decided for this repo) | claudiu-decean | done |
