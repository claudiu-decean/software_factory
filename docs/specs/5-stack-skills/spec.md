# Spec 0003: Detailed stack skills that the factory creates itself

- **Status:** Approved
- **Author:** Claude (factory-workflow) · **Approver:** claudiu-decean · **Date:** 2026-12-30
- **Issue:** https://github.com/claudiu-decean/software_factory/issues/5
- **PR:** <link>

## Problem
Stack knowledge lives in six short guides (117 lines in total) inside
factory-new-project. They are too thin to guide real work: no
integration-testing setup, no security pitfalls, no framework patterns.

When a project picks a stack or framework the factory does not know, agents
improvise, and nothing they learn flows back into the factory.

## Goals
- Detailed, source-cited skills at two levels: `stack-<lang>` and `stack-<lang>-<framework>`.
- All six built-in stacks have a detailed language skill.
- When a new project (or a bootstrapped repo) uses an uncovered stack or
  framework, the agent extends the factory through its own GitHub flow,
  continues with the draft, and reinstalls once the PR merges.

## Non-goals
- Framework skills for every framework up front (they are created on demand).
- Automatic merging of factory changes without human approval.

## Users and stories
### S1: Detailed language skills
As an agent working in a project, I want a detailed skill for its language, so that tooling, tests, security, and packaging follow vetted practice.

**Acceptance criteria**
- AC1.1: Given the factory, then `stack-python`, `stack-typescript-node`, `stack-go`, `stack-java-kotlin`, `stack-dotnet`, and `stack-rust` exist. Each covers the toolchain, layout, lint/format/type config, unit testing, integration testing, security, dependencies, packaging/Docker/CI, observability, common mistakes, and a definition of done.
- AC1.2: Given any `stack-*` skill, then its metadata has `stack`, `sources` (a non-empty list of https URLs), and `verified` (YYYY-MM-DD), plus `framework` for framework skills; the validator rejects it otherwise.
- AC1.3: Given a scaffold stack pack `templates/stacks/<s>`, then `skills/stack-<s>` exists (validator-enforced), and factory-new-project points to it instead of the old short guides.

- AC1.4: Given the factory, then the framework skill `stack-python-pytorch` exists. It covers environment and CUDA/MPS wheels, reproducibility (seeds, determinism), data loading, the training loop and mixed precision, checkpointing, testing models (shape, overfit-one-batch, gradient checks, CPU-only CI), performance (`torch.compile`, profiling), distributed basics, serialization safety (`weights_only`), and serving and export. *(Added at the user's request during build, 2026-12-30.)*

### S2: Coverage check
As an agent creating or onboarding a project, I want to know whether the factory covers the chosen stack and framework, so that gaps are caught before scaffolding.

**Acceptance criteria**
- AC2.1: Given `stack_coverage.py --stack <lang> [--framework <fw>]`, then it prints JSON saying whether the language skill, the framework skill, and the scaffold pack exist, and where the factory root is.
- AC2.2: Given the factory root, then it is resolved from `$SOFTWARE_FACTORY_ROOT`, then `~/.software-factory/factory-root` (written by `install.sh`), then the realpath of the script itself.
- AC2.3: Given factory-new-project after the interview (and factory-bootstrap after detection), then the coverage check runs, and meta-stack-skill is invoked for any gap.

### S3: Self-extension through the flow
As the factory owner, I want missing stack skills to come back as reviewed PRs, so that the factory improves without silent drift.

**Acceptance criteria**
- AC3.1: Given a gap, when meta-stack-skill runs, then it creates a factory issue, an issue-linked worktree in the factory repo, a source-cited draft skill (plus a scaffold pack for a new language), an eval, and a PR with auto-merge. The project continues with the draft.
- AC3.2: Given the factory PR merged after human approval, then the agent runs `git pull --ff-only` and `install.sh --global` (and `--project` if the project vendors the factory), then cleans up the worktree.

## Non-functional requirements
| Area | Requirement |
|---|---|
| Accuracy | Every stack skill cites official documentation; claims about versions or tools carry a verified date |
| Size | SKILL.md ≤ 500 lines; deeper material in references/ |
| Safety | No edits to installed copies; factory changes only via PR plus human approval |

## Open questions
| # | Question | Owner | Due |
|---|---|---|---|
