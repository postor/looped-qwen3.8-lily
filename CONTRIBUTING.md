# Contributing

Open an issue with the exact base revision, adapter SHA256, T, projection settings, engine commit, macOS/GPU and a minimal reproduction. Redact credentials and private prompts; share relevant startup/error lines instead of entire conversations.

Preserve original base behavior when interventions are disabled. Logical visits need independent caches; accounting, snapshots and persistence must follow the same schedule. Unsupported combinations must fail explicitly, and adapter loading must be strict.

```sh
cargo build --release --locked --bin lily
cargo test --locked --lib kernels::looped::tests
cargo test --locked --lib qwen4exp::model::looped_tests
```

GPU tests require suitable Apple hardware. CI type-checks the macOS engine; it does not run GPU execution. Use focused checks for small changes; do not make a regular test silently download 107 GB or load the model. For graph/state changes, explain numerical conventions, cache behavior and validation performed. Run large-model or benchmark commands intentionally.

Keep changes focused, document user-visible behavior, preserve notices and identify modified files. Engine contributions are under Apache-2.0; this does not alter third-party model asset licenses.
