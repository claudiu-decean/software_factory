---
name: stack-rust
description: >-
  Rust practices for this factory: rustup stable with rust-toolchain.toml,
  edition 2024, lib and bin layout, rustfmt, clippy with denied warnings,
  unit, doc, and integration tests (cargo-nextest, proptest, insta,
  testcontainers, axum oneshot), unsafe policy, cargo-deny and RustSec,
  Cargo.lock and MSRV, release profiles, distroless Docker, CI, and
  tracing with OpenTelemetry. Use when writing, testing, reviewing, or
  setting up Rust code, or when a project picks the rust stack.
license: MIT
metadata:
  phase: stack
  version: 1.0.0
  stack: rust
  sources: [https://blog.rust-lang.org/releases/, https://doc.rust-lang.org/edition-guide/rust-2024/, https://rust-lang.github.io/rustup/overrides.html, https://doc.rust-lang.org/cargo/reference/manifest.html, https://doc.rust-lang.org/clippy/, https://doc.rust-lang.org/book/ch11-03-test-organization.html, https://nexte.st/, https://embarkstudios.github.io/cargo-deny/, https://rustsec.org/, https://docs.rs/testcontainers/latest/testcontainers/, https://docs.rs/tracing/latest/tracing/, https://doc.rust-lang.org/cargo/faq.html]
  verified: 2026-12-30
  next: [build-implement-tdd]
---

# Rust stack

> **Template baseline vs current (2026-12-30):** the scaffold tracks
> `stable` (a new release every 6 weeks) with **edition 2024**. That stays
> current automatically. Pin the toolchain in `rust-toolchain.toml` when you
> need reproducible CI, and declare an MSRV (`rust-version`) for libraries.

## Toolchain
| Concern | Tool | Command (via `make`) |
|---|---|---|
| Compiler | rustup `stable` (optionally pinned in `rust-toolchain.toml` with `components = ["rustfmt", "clippy"]`) | `rustc --version` |
| Format | **rustfmt** (`rustfmt.toml`) | `make format` / `make lint` |
| Lint | **clippy** `--all-targets --all-features -- -D warnings` (+ `pedantic` warn) | `make lint` |
| Check | `cargo check --all-targets` | `make typecheck` |
| Tests | `cargo test` (or **cargo-nextest** for speed and isolation) | `make test` |
| Supply chain | **cargo-deny** (advisories, licenses, bans, sources) | `make audit` |
| Static analysis | CodeQL `rust` | CI |

- Install tools with `cargo install --locked <tool>` (without `--locked`,
  builds can break), or use `taiki-e/install-action` in CI.

## Project layout
```
Cargo.toml  Cargo.lock (committed)  rustfmt.toml  deny.toml  rust-toolchain.toml (optional)
src/lib.rs   # all logic, testable
src/main.rs  # thin binary: parse args/config, init tracing, call into lib
tests/       # integration tests: each file is a separate crate using the public API
benches/     # criterion benchmarks (optional)
```
- Workspaces for multiple crates: `[workspace.dependencies]` and
  `[workspace.lints]` keep versions and lint policy in one place.
- **Service:** `axum` + `tokio`. Build the `Router` in the library
  (`pub fn app(state: AppState) -> Router`) so tests can drive it.
  `tower-http` provides tracing, timeouts, and body limits.

## Lint, format, and types
- Lint policy in `Cargo.toml`:
  ```toml
  [lints.rust]
  unsafe_code = "forbid"
  [lints.clippy]
  pedantic = { level = "warn", priority = -1 }
  unwrap_used = "deny"
  expect_used = "warn"
  ```
  CI denies warnings, so pedantic findings must be fixed or allowed locally
  with a reason (`#[allow(clippy::x, reason = "...")]`).
- Errors: `thiserror` for library error enums, `anyhow` (with
  `.context(...)`) in binaries. Never use `unwrap()` in library code.
- Make illegal states unrepresentable: newtypes (`struct UserId(Uuid)`),
  enums instead of booleans and strings, and builders for complex
  construction.
- Document public items (`#![warn(missing_docs)]` for libraries). Doc
  examples are tests.

## Unit tests
- Put a `#[cfg(test)] mod tests` next to the code. Test private functions
  there when it is valuable.
- Use `proptest` for parsers, serializers, and invariants (round-trips),
  and `insta` snapshots for large structured outputs (review them with
  `cargo insta review`).
- Async: `#[tokio::test]`. Use `tokio::time::pause()` for time-dependent
  code instead of sleeping.
- Use `cargo nextest run` for speed and per-test process isolation. Doc
  tests still need `cargo test --doc`.

## Integration tests
Required for every acceptance criterion that crosses a boundary; see
define-test-plan.
- Put them in `tests/*.rs`, using only the public API. Share helpers via
  `tests/common/mod.rs`.
- **Your HTTP API:** build `app(state)` and call
  `router.oneshot(Request::builder()...)` (`tower::ServiceExt`), with no
  network needed. Or bind to `127.0.0.1:0` and use `reqwest`.
- **Databases and queues:** use **testcontainers** (with the
  `testcontainers-modules` postgres feature), and migrations via `sqlx
  migrate`. `#[sqlx::test]` can give each test a fresh database.
- **HTTP APIs you call:** use `wiremock` (the wiremock-rs crate) mock
  servers, and assert on the requests received.
- Gate slow or container tests behind a cargo feature
  (`--features integration`) or `#[ignore]`, and run them in their own CI
  job.

## Security
- `unsafe_code = "forbid"` by default. If `unsafe` is truly needed, isolate
  it in one module with `// SAFETY:` comments, and test it under Miri.
- **cargo-deny** in CI: RustSec advisories, a license allowlist, banned and
  duplicate crates, and only crates.io (or allowlisted git) sources.
- Parse, don't validate: deserialize into strict types (`serde` with
  `deny_unknown_fields` where appropriate), and limit sizes before you
  allocate.
- SQL: `sqlx` query macros or binds, never `format!` into SQL.
- Secrets: the `secrecy` crate (`SecretString`) to avoid accidental `Debug`
  logging. Generate tokens with `rand`'s OS-backed RNG.
- Panics are denial of service in servers. Avoid them on request paths,
  and add a `CatchPanicLayer` as a last resort.

## Dependencies
- **Commit `Cargo.lock`** for binaries *and* libraries (current Cargo
  guidance). CI builds with `--locked`.
- Upgrade with `cargo update` (semver-compatible), or `cargo upgrade`
  (cargo-edit) for majors. Dependabot (cargo) opens PRs.
- Keep features minimal (`default-features = false`, then opt in). Each
  dependency adds compile time and supply-chain risk.
- Libraries declare `rust-version` (MSRV) and test it in CI.

## Packaging, Docker, and CI
- Release profile: `[profile.release] lto = "thin"`, `codegen-units = 1`,
  `strip = true`, `panic = "abort"` for services if you don't need
  unwinding.
- Docker (`--docker` add-on): the builder is `rust:1-bookworm`, with deps
  cached via `cargo-chef` or a dummy build. The runtime is
  `gcr.io/distroless/cc-debian12:nonroot`; use `static` for musl builds.
- CI:
  - `dtolnay/rust-toolchain` (SHA-pinned, with `toolchain: stable`) and
    `Swatinem/rust-cache`, then `make lint typecheck test build audit`.
  - The `ci` job is the required check.
- Distributing binaries: cargo-dist or GoReleaser-style release workflows
  with checksums.

## Observability
- `tracing` for logs and spans (`#[instrument(skip(secret))]`), with
  `tracing-subscriber` and a JSON formatter and `EnvFilter` (`RUST_LOG`).
- OpenTelemetry: `tracing-opentelemetry` plus `opentelemetry-otlp`, and
  `tower-http` `TraceLayer` for request spans.
- Metrics: the `metrics` crate with a Prometheus exporter, or OTel
  metrics. Health and readiness routes in axum.

## Common mistakes
- `unwrap()`/`expect()` on request paths. Return errors and map them to
  HTTP responses (`IntoResponse` for your error type).
- Holding a `std::sync::Mutex` guard across `.await`. Use
  `tokio::sync::Mutex`, or restructure (clippy `await_holding_lock` catches
  it).
- Blocking work (CPU-heavy, sync I/O) on the async runtime. Use
  `spawn_blocking`.
- Over-cloning to satisfy the borrow checker. Restructure ownership, or use
  `Arc` deliberately.
- Making everything `pub`. Keep the API small: `pub(crate)` by default.
- Feature-flag combinations never tested. Use `cargo hack --feature-powerset
  check` for libraries.

## Definition of done
- [ ] `make lint typecheck test build audit` green; clippy has zero warnings
- [ ] No `unwrap` in library code; `unsafe` forbidden or isolated with SAFETY notes
- [ ] Unit + doc tests; **integration tests** in `tests/` for every boundary AC
- [ ] `Cargo.lock` committed; cargo-deny clean; MSRV declared for libraries
- [ ] Public items documented; errors typed (`thiserror`) or contextual (`anyhow`)
- [ ] `tracing` spans on request paths; health endpoints for services
