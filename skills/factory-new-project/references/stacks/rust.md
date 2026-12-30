# Stack guide: rust

**Tools:** stable toolchain (edition 2024), rustfmt, clippy (`-D warnings`,
pedantic warns, `unwrap_used`), `unsafe_code = forbid`, cargo test,
cargo-deny (advisories, licenses, bans, sources). CodeQL: `rust`.

**Layout:** `src/lib.rs` (logic) + `src/main.rs` (thin binary); integration
tests in `tests/`.

**After scaffolding:**
1. `cargo build` creates `Cargo.lock`. Commit it for binaries.
2. Service: `axum` + `tokio`, `tracing` for logs and spans, `thiserror` for
   library errors and `anyhow` in binaries.
3. Use `proptest` for parsers and serializers.

**Conventions:** no `unwrap()`/`expect()` in library code; return `Result`.
Document public items.
