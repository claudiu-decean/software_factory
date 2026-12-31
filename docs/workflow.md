# The factory lifecycle

## Feature flow (Full track, GitHub-native)

```mermaid
flowchart TD
  A[define-requirements-spec] -->|human approves spec| B[gh_flow issue<br/>issue + AC checklist<br/>or sub-issues]
  B --> C[define-architecture-design]
  C --> D[define-test-plan<br/>unit + integration per AC]
  D --> E[define-task-breakdown]
  E --> F[gh_flow branch<br/>linked to issue]
  F --> G[build-implement-tdd<br/>red → green → refactor]
  G --> H[verify-security-review<br/>verify-static-analysis]
  H --> I[ship-documentation]
  I --> J[gh_flow pr<br/>Closes #n + test plan]
  J --> K[mandatory: separate reviewer agent<br/>gh_flow review posted on PR]
  K -->|changes requested| G
  K -->|no blocking findings| K2[gh_flow automerge]
  K2 --> L{human approves<br/>+ required checks green}
  L -->|GitHub auto-merge, squash| M[merged · branch deleted · issue closed]
```

## Self-extension loop (stack skills)

```mermaid
flowchart LR
  P[project: stack chosen] --> C{stack_coverage.py}
  C -- covered --> T[stack_tailor.py apply: copy into the repo] --> L[load stack-lang + stack-lang-framework] --> W[continue the project]
  W -. stack changes: check at task start and Self-verify .-> T
  C -- missing --> M[meta-stack-skill]
  M --> I[factory issue + worktree] --> D[draft skill, sources, eval] --> PR[factory PR, agent review, auto-merge]
  D -. draft used immediately .-> W
  PR -->|human approves, CI green| MG[merged] --> R[git pull + stack_tailor.py apply + cleanup]
```
Installed copies are never edited. Factory changes always arrive as
reviewed PRs.

## All skills by phase

```mermaid
flowchart LR
  subgraph Define
    S[define-requirements-spec] --> D[define-architecture-design] --> TP[define-test-plan] --> T[define-task-breakdown]
  end
  subgraph Build
    I[build-implement-tdd]
    DBG[build-debugging]
    R[build-refactoring]
  end
  subgraph Verify
    CR[verify-code-review]
    SR[verify-security-review]
    SA[verify-static-analysis]
    TS[verify-testing-strategy]
    PR[verify-performance-review]
  end
  subgraph Ship
    DOC[ship-documentation] --> GIT[ship-git-workflow] --> REL[ship-release-management]
    CI[ship-ci-cd-pipeline]
  end
  subgraph Operate
    INC[ops-incident-response]
    OBS[ops-observability]
    DEP[ops-dependency-upgrade]
    MIG[ops-database-migration]
    RB[ops-runbook-authoring]
  end
  GH[factory-github-flow] -.issue / branch / PR / review.- S
  GH -.- GIT
  GH -.- CR
  NP[factory-new-project] --> S
  BS[factory-bootstrap] --> S
  T --> I --> SR --> SA --> DOC
  DBG --> I
  REL --> OBS
  INC --> DBG
  INC --> RB
```

`factory-workflow` is the orchestrator. It routes each request to a track
and enforces the gates.

| Track | Sequence | Human gates |
|---|---|---|
| Greenfield | new-project, then the Full track | GitHub repo creation; spec |
| Full | spec → issue → design → test plan → tasks → linked branch → TDD → security/static → docs → PR → **agent review** → auto-merge on | spec; design if risky; **PR approval** (GitHub then merges) |
| Fix | debugging → fix issue → linked branch → regression test → PR → **agent review** | PR approval |
| Light | refactoring → branch → PR → **agent review** | PR approval |
| Offline | Full track without issue, branch link, or auto-merge; local review | spec; merge |
| Ops | incident, observability, dependencies, or migration skill | every production action |

**State** lives in `docs/specs/<id>-<slug>/` (`spec.md`, `design.md`,
`test-plan.md`, `tasks.md`, `status.md`, `.github-flow.json`), so any tool or a fresh session can pick up where
the last one left off.

**Agents per phase.** Where the tool supports subagents, the phases map to
these roles:
- `product-analyst` for spec and issue
- `architect` for design and plan
- `qa-engineer` for the test plan
- `implementer` for build
- `reviewer`, `security-auditor`, and `qa-engineer` for verify
- `tech-writer` for docs
- `release-manager` for ship
- `sre` for operate
