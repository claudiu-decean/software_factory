---
name: build-refactoring
description: >-
  Improves code structure without changing behavior, in small, safe,
  test-protected steps (extract, rename, move, inline, simplify). Use for
  cleanup, reducing duplication or complexity, preparing code for a feature
  ("make the change easy, then make the easy change"), or when the user says
  "refactor", "clean up", "simplify", or "tech debt".
license: MIT
metadata:
  phase: build
  version: 1.0.0
  inputs: [target code, motivation]
  outputs: [behavior-preserving commits]
  next: [verify-code-review]
---

# Refactoring

## Procedure
1. **State the goal**: which smell (duplication, a long function, a bad
   name, tight coupling, deep nesting) and why it matters now.
2. **Secure a safety net.** Make sure tests cover the behavior you are
   touching. If they do not, first add characterization tests that pin down
   the current behavior, even if it is odd.
3. **Take small steps.** Apply one named refactoring at a time (Extract
   Function, Rename, Move, Inline, Replace Conditional with Polymorphism,
   Introduce Parameter Object, ...). Run the tests after each step. Prefer
   automated IDE or LSP refactorings where available.
4. **Commit often**: `refactor(scope): extract X from Y`.
5. **Never mix** a behavior change with a refactoring in one commit. If you
   find a bug, note it and fix it separately with a test.
6. **Measure** before and after when the goal is complexity or performance
   (complexity metrics, benchmarks).

## Rules
- Public APIs: keep them backward compatible, or deprecate first.
- Large-scale changes: use codemods or scripts, and review a sample of the
  diff by hand.
- Stop when the goal is met. Do not refactor beyond the stated scope.

## Definition of done
- [ ] Tests green after every step; no behavior change (no test semantics changed)
- [ ] The stated smell is measurably reduced
- [ ] Commits contain refactoring only
