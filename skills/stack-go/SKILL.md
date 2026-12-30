---
name: stack-go
description: >-
  Go practices for this factory: Go modules and toolchain pinning,
  cmd/internal layout, gofmt, go vet, golangci-lint v2 with gosec,
  table-driven and race-enabled tests, integration tests (build tags,
  httptest, testcontainers-go), security pitfalls, govulncheck, static
  binaries, distroless Docker, CI, slog, and OpenTelemetry. Use when writing,
  testing, reviewing, or setting up Go code, or when a project picks the go
  stack.
license: MIT
metadata:
  phase: stack
  version: 1.0.0
  stack: go
  sources: [https://go.dev/doc/devel/release, https://go.dev/doc/go1.27, https://go.dev/doc/modules/managing-dependencies, https://golangci-lint.run/docs/, https://go.dev/doc/security/vuln/, https://pkg.go.dev/testing, https://golang.testcontainers.org/, https://pkg.go.dev/log/slog, https://opentelemetry.io/docs/languages/go/]
  verified: 2026-12-30
  next: [build-implement-tdd]
---

# Go stack

> **Template baseline vs current (2026-12-30):** the scaffold's `go.mod`
> and builder image use Go 1.25. **Go 1.27** was released on 2026-08-19,
> and Go supports only the two newest releases (1.26 and 1.27). **Bump new
> projects to 1.27**: set `go 1.27` in `go.mod` and use the `golang:1.27`
> builder image. Go 1.27 adds generic methods and `encoding/json/v2`.

## Toolchain
| Concern | Tool | Command (via `make`) |
|---|---|---|
| Build and modules | `go` (version in `go.mod`, plus an optional `toolchain` line) | `make build` |
| Format | `gofmt` (golangci-lint can also run `gofumpt` and `goimports` as formatters) | `make format` |
| Vet / "typecheck" | `go vet ./...` | `make typecheck` |
| Lint | **golangci-lint v2** (staticcheck, gosec, errorlint, revive, …) | `make lint` |
| Tests | `go test -race -covermode=atomic -coverprofile=…` | `make test` |
| Vulnerabilities | **govulncheck** (reachability-aware) | `make audit` |
| Static analysis | CodeQL `go` (autobuild) | CI |

- Track developer tools in `go.mod` with the `tool` directive
  (`go get -tool golang.org/x/vuln/cmd/govulncheck`, then
  `go tool govulncheck`), rather than `@latest` installs, so versions are
  locked.

## Project layout
```
go.mod go.sum (both committed)
cmd/<name>/main.go     # thin: parse config, wire deps, run, handle signals
internal/<domain>/     # application code; not importable by other modules
pkg/                   # only for code intentionally imported by other modules
```
- Organize packages by domain (`internal/orders`), not by layer
  (`internal/models`).
- **Service:**
  - Use `net/http` with method and path patterns
    (`mux.HandleFunc("GET /orders/{id}", h)`), or chi.
  - Pass `context.Context` as the first parameter on every request path.
  - Set `http.Server` timeouts, and shut down gracefully on SIGTERM with
    `signal.NotifyContext`.

## Lint, format, and types
- golangci-lint v2 config (`.golangci.yml`, `version: "2"`): the `standard`
  linters plus `gosec`, `errorlint`, `revive`, `gocyclo`, `bodyclose`,
  `noctx`, and `contextcheck`. Keep `errcheck` on, because ignored errors
  are the main source of Go bugs.
- Wrap errors with context, `fmt.Errorf("load order %s: %w", id, err)`.
  Compare with `errors.Is` and `errors.As`, never by string.
- Accept interfaces, return concrete structs. Define interfaces where they
  are consumed, and keep them small.
- Have no package-level mutable state; inject dependencies through
  constructors (`NewService(repo Repo, clock func() time.Time)`).

## Unit tests
- Table-driven tests with `t.Run(tc.name, …)` and `t.Parallel()`. Use
  `t.Context()` for contexts, and `t.Cleanup` for teardown.
- Use `testing/synctest` for code with timers and goroutines (no real
  sleeps), and fake clocks through injection.
- Test the exported behavior from `package foo_test` (black box). Use
  internal tests only for tricky internals.
- Use `cmp.Diff` (go-cmp) for readable struct diffs. Fuzz parsers with
  `func FuzzX(f *testing.F)`.
- The race detector is always on in CI (`-race`); a race is a failing test.

## Integration tests
Required for every acceptance criterion that crosses a boundary; see
define-test-plan.
- Put them behind a build tag, `//go:build integration`, and run them with
  `go test -race -tags=integration ./...` in their own CI job.
- **Your HTTP handlers:** use `httptest.NewServer(app.Routes())` or
  `httptest.NewRecorder`, with the real router, middleware, and
  serialization.
- **Databases and queues:** use **testcontainers-go**
  (`postgres.Run(ctx, "postgres:17-alpine", …)`). Start the container once
  in `TestMain`, run migrations, and isolate each test with a transaction or
  schema.
- **HTTP APIs you call:** point the client at an `httptest.Server` fake,
  and assert on the requests. Never call real third parties in CI.

## Security
- Run `gosec` through golangci-lint, and **govulncheck** in CI. It only
  reports vulnerabilities your code actually reaches, so treat every
  finding as real.
- SQL: use `database/sql` placeholders (`$1`), never `fmt.Sprintf`.
- Commands: `exec.CommandContext(ctx, "git", args...)`, with no shell.
- Paths from users: use `os.Root` (opened on the base directory) to block
  traversal.
- Templates: use `html/template` for HTML (it auto-escapes), never
  `text/template`.
- Randomness: use `crypto/rand` for tokens and secrets. `math/rand/v2` is
  only for non-security uses.
- HTTP servers: set `ReadHeaderTimeout`, `ReadTimeout`, `WriteTimeout`,
  and `IdleTimeout`, and cap body size with `http.MaxBytesReader`. Clients
  get a `Timeout`.

## Dependencies
- Commit `go.mod` and `go.sum`. Run `go mod tidy` before committing; CI
  can check `git diff --exit-code go.mod go.sum`.
- Upgrade with `go get -u=patch ./...` (patches), or `go get
  module@version` for targeted bumps. Dependabot (gomod) opens PRs.
- Prefer the standard library. Each new module is supply-chain surface;
  check its maintenance and license.

## Packaging, Docker, and CI
- Build: `CGO_ENABLED=0 go build -trimpath -ldflags="-s -w -X main.version=$(VERSION)" ./cmd/<name>`
  produces a static binary.
- Docker (`--docker` add-on): use the `golang:<ver>` builder, then
  `gcr.io/distroless/static-debian12:nonroot`, with just the binary and no
  shell.
- CI:
  - `actions/setup-go` with `go-version-file: go.mod` (cached), then the
    `golangci-lint-action` and `make typecheck test build audit`.
  - The `ci` job is the required check.
- Releases: Release Please tags, plus GoReleaser if you publish binaries.

## Observability
- Log with `log/slog` and `slog.NewJSONHandler` in services. Pass the logger
  (or attach request attributes) through context-aware handlers. Never log
  secrets.
- OpenTelemetry Go: wrap handlers with `otelhttp.NewHandler`, and clients
  with `otelhttp.NewTransport`. Export via OTLP.
- Expose `/healthz` and `/readyz`, plus Prometheus or OTel metrics for
  rate, errors, and duration. `net/http/pprof` goes on an internal port
  only.

## Common mistakes
- Ignoring errors (`_ = f()`), or `panic` in library code.
- Goroutine leaks: every goroutine needs a way to stop (a context or a
  closed channel). Go 1.27 can profile leaks.
- A loop variable captured by goroutines: fixed since Go 1.22, but still
  watch for shared slices and maps without locks.
- A nil map write, or a nil pointer from an unchecked type assertion
  (`v := x.(T)` without `, ok`).
- `defer` inside long loops (deferred until the function returns), and not
  closing `resp.Body` (`bodyclose` catches it).
- `time.Now()` scattered through the code. Inject a clock for testability.

## Definition of done
- [ ] `make lint typecheck test build audit` green; tests run with `-race`
- [ ] `go.mod`/`go.sum` tidy and committed; Go version is a supported release
- [ ] Errors wrapped with context; no ignored errors
- [ ] Unit tests table-driven; **integration tests** (tagged) for every boundary AC
- [ ] Server and client timeouts set; graceful shutdown
- [ ] govulncheck clean, or findings triaged with an issue
