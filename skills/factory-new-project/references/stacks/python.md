# Stack guide: python

**Tools:** Python ≥3.12, uv (env, deps, lockfile, build), ruff (lint + format;
`S` rules = bandit security checks), mypy `--strict`, pytest + pytest-cov
(80% gate), pip-audit. CodeQL: `python`.

**Layout:** `src/<package>/` (src layout), `tests/` mirrors it. `pyproject.toml`
is the single config file.

**After scaffolding:**
1. `uv sync` creates `uv.lock`. Commit it.
2. Service/API: add `fastapi` + `uvicorn` (or the framework the user chose),
   `src/<pkg>/api.py`, and tests with `httpx.AsyncClient`/`TestClient`.
   CLI: `typer` or `argparse` and a `[project.scripts]` entry point.
   Library: keep dependencies minimal; add `py.typed`.
3. Settings come from the environment (`pydantic-settings`), never hardcoded.

**Conventions:** type hints everywhere; no bare `except`; logging with the
`logging` module (structured JSON in services); dataclasses or pydantic for
models.
