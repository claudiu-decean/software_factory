.DEFAULT_GOAL := help
.PHONY: help setup lint format typecheck test build audit run clean
SLN := {{name}}.slnx

help: ## Show targets
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*## "}{printf "  %-10s %s\n",$$1,$$2}'

setup: ## Restore packages
	dotnet restore $(SLN)

lint: ## Formatting + analyzer check
	dotnet format $(SLN) --verify-no-changes

format: ## Apply formatting and fixes
	dotnet format $(SLN)

typecheck: ## Build with analyzers, warnings as errors
	dotnet build $(SLN) --no-restore -warnaserror

test: ## Tests with coverage
	dotnet test $(SLN) --collect:"XPlat Code Coverage" --results-directory coverage

build: ## Release build
	dotnet build $(SLN) -c Release

audit: ## Fail on vulnerable packages (incl. transitive)
	dotnet list $(SLN) package --vulnerable --include-transitive 2>&1 | tee /dev/stderr | (! grep -q "has the following vulnerable packages")

run: ## Run the app
	dotnet run --project src/App

clean:
	dotnet clean $(SLN); rm -rf coverage
