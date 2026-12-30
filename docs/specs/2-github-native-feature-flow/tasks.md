# Tasks 0001: GitHub-native feature flow

Verify command (all tasks): `python3 scripts/validate.py && python3 scripts/sync.py --check && python3 -m unittest discover -s tests`

## T1: gh_flow.py issue, branch, pr, review, status  (covers AC1.1, AC1.2, AC1.3, AC2.1, AC4.1, AC4.2, AC4.3, AC4.4)
- Tests: TC1–TC6, TC8–TC13
- [x] Implemented with tests and a fake gh

## T2: factory-github-flow and define-test-plan skills  (covers AC3.1)
- Tests: TC7
- [x] SKILL.md files, templates, evals

## T3: Wire the flow into existing skills, agents, commands, templates  (covers AC4.1, AC4.2)
- [x] factory-workflow tracks, TDD integration-test rule, review posting, /feature

## T4: Docs and CI  (covers AC4.4)
- [x] workflow.md, README, AGENTS.md; unit tests in validate.yml

## T5: Verify all ACs end-to-end on GitHub  (covers AC1.1, AC2.1, AC4.1, AC4.2, AC4.3)
- Tests: TC14
- [ ] Run this flow on this repository and merge via auto-merge after approval
