# Integrations with existing Rust tools

Start with [Clippy](clippy/README.md) for a low-dependency demonstration of
native compiler diagnostics and correct classification of intentionally
introduced changes. This requires two pinned Rust nightlies with the Clippy
component, a Python 3.11+ environment, and no new compiler APIs.

Use [Kani](kani/README.md) for an actual CBMC-backed verifier integration.
It builds pinned stock Kani from source, installs its backend using Kani's
upstream Ubuntu installer and verifies selected upstream proof harnesses.
This is substantially heavier; use an authorized isolated environment.

Both adapters write exactly the same Compatibility Kit v1 semantic output
format and preserve the original native tool output in evidence stderr logs.
They are **examples**, not official upstream integrations or endorsements.

See [P10 experimental scope and evidence](../docs/COMPATIBILITY_KIT_P10_CONSUMERS.md).

## Executed pilot checkpoints

- Clippy final [CI 50526592571](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50526592571): 19 fail-closed parser/selector tests; four ordinary native lint decisions passed; a real source mutation produced two detected semantic_regression results while two unchanged controls passed. Original success and failure evidence independently replayed.
- Kani final [CI 50525964334](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50525964334): 12 fail-closed native Kani parser tests and fourteen native proof decisions (twelve verified and two deliberately refuted) across two source/compiler pins; original evidence independently replayed. A separate earlier Kani run also passed.

Both pilot adapters were written by us. Clippy's generic adapter is 168 physical lines, and the Kani-specific build and native verifier adapter scripts total 269 physical lines. These are source-size proxies, not measured integration time or net labor savings. Clippy's existing tooling already reports its native warnings; the additional demonstrated capability here is registered cross-toolchain semantic comparison and independently auditable decision evidence.
