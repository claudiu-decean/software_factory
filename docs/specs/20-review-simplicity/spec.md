# Spec 20: code review checks for over-engineering and unneeded changes

- **Status:** Approved
- **Author:** Claude (factory-workflow) · **Approver:** claudiu-decean · **Date:** 2026-12-30
- **Issue:** https://github.com/claudiu-decean/software_factory/issues/20
- **PR:** https://github.com/claudiu-decean/software_factory/pull/21

## Problem
`verify-code-review` only has a generic "Design" check. Nothing asks the
reviewer whether a change does more than its intent needs, so speculative
abstractions, unused options and drive-by edits get through review.

## Goals
- Reviews flag over-engineering and unneeded changes, and propose the simpler version.
- The implementer skill states the same rule, so code is written the way it will be reviewed.

## Non-goals
- New tooling or automated complexity metrics.
- Changing the other verify-* skills.

## Users and stories
### S1: Simplicity in review
As a maintainer, I want reviews to push back on over-engineering and unrelated changes, so that PRs stay small and simple.

**Acceptance criteria**
- AC1.1: Given the code-review skill, then its check order has a "Simplicity and scope" check right after Tests, covering speculative generality, one-off helpers and pass-through wrappers, defensive code for impossible cases, unneeded dependencies, unrelated changes mixed in, and diff size out of proportion to the intent.
- AC1.2: Given a simplicity finding, then it proposes the simpler version; it is Minor by default and Major when it adds a public API, a dependency, or unrelated changes large enough to hide the real change.
- AC1.3: Given the review template, then it has an Intent fit line, and the skill's definition of done includes the scope check.
- AC1.4: Given a sample diff that adds an unused config flag and an unrelated rename, when the reviewer agent reviews it, then it flags both and suggests removing them.

### S2: Same rule for the implementer
As a maintainer, I want the implementer to avoid what review will flag.

**Acceptance criteria**
- AC2.1: Given build-implement-tdd, then its rules say to change only what the task needs: no speculative abstractions, flags, or drive-by edits.

### S3: Triggering and budgets
**Acceptance criteria**
- AC3.1: Given the code-review description mentions over-engineering, then the validator shows 0 errors, the description stays under 350 chars, and the listing stays at or under 8,000 chars.
- AC3.2: Given the eval file, then it has the should-trigger query "Is this PR over-engineered?" and a near miss "Simplify this module's code" expecting build-refactoring; paired trigger evals show no regression against main.

## Sources
- Google eng-practices, "What to look for in a code review": Complexity and over-engineering.
- Anthropic prompting guidance for Claude: only make changes directly requested or clearly necessary.
- YAGNI; "the simplest thing that could possibly work" (Kent Beck).

## Open questions / risks
- Reviewers may over-flag; the rule "do not ask for extra abstraction" and the Minor default limit noise.
