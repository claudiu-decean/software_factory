# Eval: stack-go

## Should trigger
- "Add an HTTP handler for orders in this Go service, with tests."
- "Set up golangci-lint and govulncheck."
- "Write integration tests against Postgres in Go."

## Should not trigger
- "Add a React component."

## Expected behavior
- [ ] Table-driven tests with `-race`; integration tests behind `//go:build integration`
- [ ] Errors wrapped with `%w`; no ignored errors
- [ ] Server and client timeouts; graceful shutdown with context
- [ ] Flags an unsupported Go version in go.mod and proposes a bump
