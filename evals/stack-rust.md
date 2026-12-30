# Eval: stack-rust

## Should trigger
- "Add an axum route with tests to this Rust service."
- "Set up clippy, rustfmt and cargo-deny for this crate."
- "Write integration tests for our sqlx repository."

## Should not trigger
- "Add a Django model."

## Expected behavior
- [ ] No `unwrap` in library code; typed errors with thiserror/anyhow context
- [ ] Integration tests in `tests/` (oneshot, testcontainers, wiremock)
- [ ] Cargo.lock committed; cargo-deny clean; `unsafe_code = "forbid"` or SAFETY notes
- [ ] tracing spans and JSON logs for services
