.DEFAULT_GOAL := help
.PHONY: help setup lint format typecheck test build audit run clean

help: ## Show targets
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*## "}{printf "  %-10s %s\n",$$1,$$2}'

setup: ## Install dependencies (incl. dev)
	uv sync --all-extras --dev

lint: ## Lint + format check (ruff incl. bandit-style S rules)
	uv run ruff check .
	uv run ruff format --check .

format: ## Auto-format and fix
	uv run ruff format .
	uv run ruff check --fix .

typecheck: ## Static type checking
	uv run mypy src tests

test: ## Run tests with coverage
	uv run pytest

build: ## Build sdist + wheel
	uv build

audit: ## Vulnerability audit of dependencies
	uv run pip-audit --skip-editable

run: ## Run the app
	uv run python -m {{package}}

clean:
	rm -rf dist .pytest_cache .mypy_cache .ruff_cache coverage .coverage
