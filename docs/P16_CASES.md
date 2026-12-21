# P16 | Locked behavioral probes

[Selection protocol](P16_PROTOCOL.md) · [Sources and assertions](../integrations/p16/cases.json)

Use edition 2021 debug test builds on Rust 1.90.0 (1159e78c4747b02ef996e55082b704c09b970588).
Change only the registered assertion within each pair. Expect a failed
challenge assertion and a passing control if the targeted fix is applied.

- [clippy::clone_on_copy](https://github.com/rust-lang/rust/blob/1.90.0/src/tools/clippy/tests/ui/clone_on_copy.rs) — Derived noncanonical Clone with a counter. The upstream example covers the lint, not this side effect.
- [clippy::unnecessary_fold](https://github.com/domios-dev/domios/commit/8e57ace7df342cb4394848cdd6674b3f2afaa4ba) — Short-circuiting would skip later updates. Keep the case even if Cargo declines the fix.
- [clippy::manual_div_ceil](https://github.com/Remade-With-Rust/rusty_dds/commit/c1d30b0a091b0d2b7ff8d6c21ecb9276e99a5b8f) — Derived debug overflow sentinel. Detect loss of a panic, not a claim that the project should preserve overflow.
- [clippy::manual_dangling_ptr](https://github.com/vdgmstd/Gearbar/commit/7f4cb0da11b4ff954ade406b99897ef5b7ea3b5e) — Numeric icon resource ID. No dereference. The control checks only non-nullness.

These are reduced tests, not full builds. The counter and panic expectations
deliberately test observability rather than normative library behavior.
