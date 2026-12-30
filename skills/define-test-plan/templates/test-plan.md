# Test plan <id>: <title>

Spec: ./spec.md · Issue: #<n>
Commands: unit `make test` · integration `<e.g. make test-integration or pytest -m integration>`

| ID | AC | Level | Test | File | Status |
|---|---|---|---|---|---|
| TC1 | AC1.1 | unit | test_export_rows_formats_amounts | tests/test_export.py | planned |
| TC2 | AC1.1 | integration | test_export_endpoint_returns_csv | tests/integration/test_export_api.py | planned |
| TC3 | AC1.2 | unit | test_export_empty_shows_message | tests/test_export.py | planned |
| TC4 | NFR-perf | integration | test_export_10k_rows_under_2s | tests/integration/test_export_perf.py | planned |

## Fixtures and test data
- <factories/builders, seeded data, containers needed>

## Manual checks
- <anything not automatable, with steps>

## Open questions
- <untestable or ambiguous criteria>
