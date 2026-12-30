# Stack guide: go

**Tools:** Go 1.25 (`go.mod`), golangci-lint v2 (standard + gosec, revive,
errorlint, gocyclo), `go vet`, `go test -race` with coverage, govulncheck.
CodeQL: `go` (autobuild).

**Layout:** `cmd/<name>/main.go` (binaries), `internal/` (private packages),
`pkg/` only for code meant to be imported by others.

**After scaffolding:**
1. `go mod tidy` creates `go.sum`. Commit it.
2. Service: `net/http` with the Go 1.22+ routing patterns (or chi), `log/slog`
   for structured logs, `context` on every request path, graceful shutdown.
3. Use table-driven tests with `t.Parallel()`. Put integration tests behind
   `//go:build integration`.

**Conventions:** wrap errors with `%w`; accept interfaces, return structs;
no package-level mutable state.
