---
description: "Deliver a feature end to end: spec, GitHub issue, test plan, linked branch, TDD, PR, mandatory agent review, auto-merge"
argument-hint: "<feature idea or issue number>"
---

Deliver this feature with the factory-workflow skill (Full track, GitHub-native): $ARGUMENTS

1. define-requirements-spec: write the spec, then STOP for my approval.
2. factory-github-flow `issue`: create the GitHub issue from the approved spec
   (it switches to sub-issues automatically for more than 5 tasks or `[P]` tasks).
3. define-architecture-design (stop for approval if risky), then
   define-test-plan, then define-task-breakdown.
4. factory-github-flow `branch`: create the branch linked to the issue.
5. build-implement-tdd: unit and integration tests first, until everything is green.
6. verify-security-review and verify-static-analysis, then ship-documentation.
7. factory-github-flow `pr`: open the PR with Closes #n and the test plan.
8. Mandatory: a separate reviewer agent reviews the PR (verify-code-review). Post its
   review, fix the findings, get the fixes reviewed, then turn on auto-merge.
9. STOP: tell me the PR is ready for my approval. GitHub merges it
   automatically once I approve and the checks are green.
   Report `gh_flow.py status <pr>`.
