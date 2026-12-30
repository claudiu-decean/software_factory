.DEFAULT_GOAL := help
.PHONY: help setup lint format typecheck test build audit run clean

help: ## Show targets
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*## "}{printf "  %-10s %s\n",$$1,$$2}'

setup: ## Download modules and dev tools
	go mod download
	go install golang.org/x/vuln/cmd/govulncheck@latest

lint: ## golangci-lint (incl. gosec, staticcheck) + gofmt check
	golangci-lint run ./...
	test -z "$$(gofmt -l .)"

format: ## Format code
	gofmt -w .
	golangci-lint run --fix ./...

typecheck: ## go vet
	go vet ./...

test: ## Tests with race detector and coverage
	mkdir -p coverage
	go test -race -covermode=atomic -coverprofile=coverage/coverage.out ./...

build: ## Build binaries
	go build -trimpath -o bin/ ./...

audit: ## Known-vulnerability check
	govulncheck ./...

run: ## Run the app
	go run ./cmd/{{name}}

clean:
	rm -rf bin coverage
