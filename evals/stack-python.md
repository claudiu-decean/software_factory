# Eval: stack-python

## Should trigger
- "Add a FastAPI endpoint with tests to this Python service."
- "Set up mypy and ruff for this package."
- "Write integration tests against Postgres for our repository layer."

## Should not trigger
- "Fix the failing Go test in cmd/server."

## Expected behavior
- [ ] Uses uv (`uv add`, `uv run`) and keeps `uv.lock` committed
- [ ] Types new code so mypy strict passes; no blanket ignores
- [ ] Adds integration tests with testcontainers or the ASGI test client for boundary ACs
- [ ] Avoids `shell=True`, `pickle`/`yaml.load` on untrusted data, naive datetimes
