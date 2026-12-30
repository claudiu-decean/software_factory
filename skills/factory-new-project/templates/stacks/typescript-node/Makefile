.DEFAULT_GOAL := help
.PHONY: help setup lint format typecheck test build audit run clean

help: ## Show targets
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*## "}{printf "  %-10s %s\n",$$1,$$2}'

setup: ## Install dependencies
	pnpm install --frozen-lockfile || pnpm install

lint: ## ESLint + Prettier check
	pnpm run lint
	pnpm run format:check

format: ## Auto-format and fix
	pnpm run format
	pnpm run lint --fix

typecheck: ## tsc --noEmit (strict)
	pnpm run typecheck

test: ## Vitest with coverage
	pnpm run test

build: ## Compile to dist/
	pnpm run build

audit: ## Vulnerability audit (prod deps)
	pnpm audit --prod

run: build ## Run the app
	node dist/index.js

clean:
	rm -rf dist coverage node_modules
