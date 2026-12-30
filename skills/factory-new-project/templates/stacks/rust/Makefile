.DEFAULT_GOAL := help
.PHONY: help setup lint format typecheck test build audit run clean

help: ## Show targets
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*## "}{printf "  %-10s %s\n",$$1,$$2}'

setup: ## Fetch deps and install cargo-deny
	cargo fetch
	cargo install --locked cargo-deny

lint: ## rustfmt check + clippy (warnings are errors)
	cargo fmt --all -- --check
	cargo clippy --all-targets --all-features -- -D warnings

format: ## Format code
	cargo fmt --all

typecheck: ## cargo check
	cargo check --all-targets

test: ## Run tests
	cargo test --all-features

build: ## Release build
	cargo build --release

audit: ## Advisories, licenses, banned crates
	cargo deny check

run: ## Run the app
	cargo run

clean:
	cargo clean
