# The factory lifecycle

```mermaid
flowchart LR
  subgraph Define
    S[define-requirements-spec] -->|human approves| D[define-architecture-design] --> T[define-task-breakdown]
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
  NP[factory-new-project] --> S
  BS[factory-bootstrap] --> S
  T --> I --> CR --> SR --> SA --> DOC
  DBG --> I
  REL --> OBS
  INC --> DBG
  INC --> RB
```

`factory-workflow` is the orchestrator. It routes each request to a track
and enforces the gates.

| Track | Sequence | Human gates |
|---|---|---|
| Greenfield | new-project, then spec, then the Full track | GitHub creation; spec |
| Full | spec, design, tasks, TDD, review, security, static analysis, docs, PR | spec; design if risky; merge |
| Fix | debugging, TDD (regression test first), review, PR | merge |
| Light | refactoring, review, PR | merge |
| Ops | incident, observability, dependencies, or migration skill | every production action |

**State** lives in `docs/specs/<id>-<slug>/` (`spec.md`, `design.md`,
`tasks.md`, `status.md`), so any tool or a fresh session can pick up where
the last one left off.

**Agents per phase.** Where the tool supports subagents, the phases map to
these roles:
- `product-analyst` for spec
- `architect` for design and plan
- `implementer` for build
- `reviewer`, `security-auditor`, and `qa-engineer` for verify
- `tech-writer` for docs
- `release-manager` for ship
- `sre` for operate
