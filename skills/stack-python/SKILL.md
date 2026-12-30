---
name: stack-python
description: >-
  Python engineering practices for this factory: uv toolchain, src layout,
  ruff, strict mypy, pytest unit and integration tests (testcontainers,
  httpx), security pitfalls, dependency locking, packaging, Docker, CI, and
  OpenTelemetry. Use when writing, testing, reviewing, or setting up Python
  code, or when a project picks the python stack. For deep learning also load
  stack-python-pytorch.
license: MIT
metadata:
  phase: stack
  version: 1.0.0
  stack: python
  sources: [https://docs.python.org/3/whatsnew/3.15.html, https://devguide.python.org/versions/, https://docs.astral.sh/uv/, https://docs.astral.sh/ruff/rules/, https://mypy.readthedocs.io/en/stable/, https://docs.pytest.org/en/stable/, https://testcontainers-python.readthedocs.io/, https://packaging.python.org/en/latest/specifications/dependency-groups/, https://opentelemetry.io/docs/languages/python/]
  verified: 2026-12-30
  next: [build-implement-tdd, stack-python-pytorch]
---

# Python stack

> **Template baseline vs current (2026-12-30):** the scaffold requires
> Python ≥ 3.12 and tests on 3.12 and 3.13. Python **3.15** was released
> on 2026-10-09, and 3.10 has reached end of life. For new projects, target
> ≥ 3.12 and add 3.14 and 3.15 to the CI matrix once your dependencies
> publish wheels for them. Check the status page in `sources` before
> choosing a version.

## Toolchain
| Concern | Tool | Command (via `make`) |
|---|---|---|
| Interpreter, venv, deps, lock, build | **uv** | `uv sync`, `uv add`, `uv lock`, `uv build` |
| Lint and format | **ruff** (`ruff check`, `ruff format`) | `make lint` / `make format` |
| Types | **mypy `--strict`** (pyright is fine if the team prefers it) | `make typecheck` |
| Tests and coverage | **pytest** + pytest-cov (80% gate) | `make test` |
| Vulnerable dependencies | **pip-audit** `--skip-editable` | `make audit` |
| Static analysis | CodeQL `python`, Semgrep, ruff `S` (bandit) rules | CI |

- Pin the interpreter in `.python-version` (`uv python pin 3.13`), and
  declare `requires-python` in `pyproject.toml`.
- Run everything through `uv run …`, which uses the project venv. Never
  `pip install` into the system Python.

## Project layout
```
pyproject.toml          # single config file: project, deps, ruff, mypy, pytest, coverage
uv.lock                 # committed
src/<package>/          # src layout: tests import the installed package, not the folder
  __init__.py  __main__.py  py.typed (libraries)
tests/
  unit/  integration/  conftest.py
```
- **Service/API:** add a framework (FastAPI + uvicorn is the default) in
  `src/<pkg>/api.py`, with settings from the environment via
  `pydantic-settings`.
- **CLI:** use `typer` or `argparse`, with a `[project.scripts]` entry
  point.
- **Library:** keep dependencies minimal, ship `py.typed`, and export a
  small public API from `__init__.py` (`__all__`).

## Lint, format, and types
- ruff config in `pyproject.toml`. Start from `select = ["E", "F", "W", "I",
  "B", "UP", "S", "SIM", "RUF", "PT", "DTZ"]`:
  - `S` (bandit) catches `subprocess(shell=True)`, `pickle`, `yaml.load`,
    and hardcoded passwords.
  - `DTZ` catches naive datetimes.
  - `B` catches mutable default arguments and loop-variable closures.
  - `PT` enforces pytest style.
  - Allow `S101` (assert) under `tests/` only, via `per-file-ignores`.
- `ruff format` is the formatter, so don't add black or isort as well.
- mypy `strict = true`, plus `warn_unreachable = true`. Type all public
  functions. Use `typing.Protocol` for seams, `TypedDict` or dataclasses
  for structured data, and never use `Any` in public signatures.
- Suppress narrowly (`# type: ignore[code]`, `# noqa: S603`) and add a
  reason comment.

## Unit tests
- Use pytest functions, not unittest classes. One behavior per test, named
  `test_<behavior>_<condition>`.
- Fixtures go in `conftest.py`. Prefer factory fixtures over shared mutable
  state, and use `tmp_path` for files and `monkeypatch` for env/config.
- Use `pytest.mark.parametrize` for tables of cases, and `hypothesis` for
  parsers, serializers, and invariants.
- Mock only at boundaries (HTTP, clock, randomness). Inject a clock rather
  than patching `datetime`.
- Config: `[tool.pytest.ini_options] addopts = "--strict-markers
  --strict-config -ra"` and `markers = ["integration: needs containers or
  network"]`. The coverage gate is in `[tool.coverage.report] fail_under =
  80`, and `__main__.py` is omitted.

## Integration tests
Required for any acceptance criterion that crosses a boundary (database,
HTTP, queue, filesystem contract); see define-test-plan.
- Put them in `tests/integration/` and mark them `@pytest.mark.integration`.
  Run them with `uv run pytest -m integration` locally, and in a separate CI
  job, so that `make test` stays fast with `-m "not integration"` if they
  are slow.
- **Real dependencies via testcontainers-python**
  (`testcontainers[postgres]`):
  ```python
  @pytest.fixture(scope="session")
  def pg_url():
      with PostgresContainer("postgres:17-alpine") as pg:
          yield pg.get_connection_url()
  ```
  Apply migrations once per session, and wrap each test in a transaction
  that rolls back.
- **HTTP APIs you expose:** use FastAPI `TestClient` or
  `httpx.AsyncClient(transport=ASGITransport(app))`, with real routing,
  validation, and serialization.
- **HTTP APIs you call:** stub them with `respx` (httpx) or a local fake
  server, and assert on the requests made. Never call real third parties in
  CI.
- Async code: use `pytest-asyncio` or `anyio`'s pytest plugin, with one
  event-loop policy per suite.

## Security
- **Never** call `pickle.load` or `yaml.load` (use `yaml.safe_load`) on
  untrusted data, `eval` or `exec`, or `subprocess` with `shell=True`. Pass
  argument lists instead.
- SQL: use parameters (`cursor.execute(sql, params)` or the ORM), never
  f-strings.
- XML from outside: use `defusedxml`. Paths from users: resolve them and
  check they stay under the base directory.
- Secrets: read them from the environment or a secret manager
  (`pydantic-settings` `SecretStr`). Generate tokens with `secrets`, not
  `random`.
- Requests: always set timeouts (`httpx` defaults to 5 s; `requests` has
  none). Verify TLS (never `verify=False`).
- Tooling: ruff `S` rules locally, CodeQL and Semgrep in CI, `pip-audit`
  for CVEs, and Dependabot (`uv` ecosystem) for updates.

## Dependencies
- Declare runtime dependencies in `[project.dependencies]`, and dev tools in
  `[dependency-groups] dev = [...]` (PEP 735; `uv add --dev`).
- **Commit `uv.lock`.** CI installs with `uv sync --locked`, which fails if
  the lock is stale.
- Upgrade deliberately: `uv lock --upgrade-package <name>`, then run the
  full suite (see ops-dependency-upgrade).
- Use lower bounds for libraries (`httpx>=0.27`). Applications rely on the
  lock file, so avoid tight upper caps.

## Packaging, Docker, and CI
- Build with `uv build` (sdist and wheel). Use a modern build backend
  (`uv_build` or `hatchling`), with no `setup.py`.
- **Docker** (`--docker` add-on): multi-stage. The builder stage uses the
  `ghcr.io/astral-sh/uv` image with `UV_COMPILE_BYTECODE=1` and
  `UV_LINK_MODE=copy`, and runs `uv sync --locked --no-dev`. The runtime
  stage is `python:<ver>-slim` and copies only `.venv` and the app. Run as
  a non-root user, add no build tools, and include a `HEALTHCHECK` for
  services.
- CI (`ci.yml`): `astral-sh/setup-uv` with caching, a matrix over supported
  Pythons, then `make lint typecheck test build audit`. The aggregate `ci`
  job is the required check.

## Observability
- Use `logging` with `logger = logging.getLogger(__name__)`. Never use
  `print` in library or service code.
- Services emit JSON logs (`structlog` or `python-json-logger`) with request
  IDs.
- Use OpenTelemetry: `opentelemetry-distro` plus `opentelemetry-instrument`
  for auto-instrumentation (FastAPI, httpx, SQLAlchemy). Export via OTLP;
  configure with `OTEL_*` env variables.
- Expose health and readiness endpoints, and add metrics for request
  rate, errors, and latency (see ops-observability).

## Common mistakes
- Mutable default arguments (`def f(x=[])`): ruff `B006` catches them.
- Naive datetimes: use `datetime.now(UTC)` and store UTC (`DTZ` rules).
- `except Exception: pass`, or catching too broadly. Catch specific errors
  and re-raise with `raise … from e`.
- Import-time side effects (DB connections, reading env at import).
  Initialize in `main()` or the app factory.
- Tests that depend on order or share global state. Use fixtures and
  `monkeypatch`.
- Blocking calls inside `async def` (requests, time.sleep): use `httpx`
  async and `asyncio.sleep`, or run them in a thread.
- Floating-point money: use `decimal.Decimal` or integer minor units.

## Definition of done
- [ ] `make lint typecheck test build audit` is green locally and in CI
- [ ] New code has type hints; mypy strict passes without new ignores
- [ ] Unit tests for logic; **integration tests** for every boundary AC (testcontainers or test client)
- [ ] `uv.lock` updated and committed when dependencies change
- [ ] No `S`-rule suppressions without a justification comment
- [ ] Logs are structured; no secrets in logs or exceptions
