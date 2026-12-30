# Eval: define-test-plan

## Should trigger
- "Write the test cases for spec 0007."
- "What should we test for the CSV export feature? Include integration tests."
- "Create a test plan mapping each acceptance criterion to tests."

## Should not trigger
- "Our coverage is 40%, audit our test suite."

## Expected behavior
- [ ] Every AC has at least one test case with ID, level, name, file, status
- [ ] ACs touching DB/HTTP/queue/filesystem/external APIs have an integration test
- [ ] NFRs covered by a test or a stated manual check
- [ ] Hands test-case IDs to define-task-breakdown
