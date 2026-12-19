# Clippy: a second real Rust tooling consumer

This adapter runs native Cargo Clippy with two controlled Cargo crates. One intentionally triggers the clippy::len_zero lint; the other is a negative control using is_empty(). The exact pinned Rust versions are November 23 and December 18, 2026.

From the repository root:

    rustup toolchain install nightly-2026-11-23 --profile minimal -c clippy
    rustup toolchain install nightly-2026-12-18 --profile minimal -c clippy
    python3 -m compatkit check integrations/clippy/compatibility.json --out /tmp/compat-clippy-pilot
    python3 -m compatkit verify /tmp/compat-clippy-pilot

The adapter records the original Cargo JSON diagnostic output on stderr, then emits one versioned compatibility decision record. Malformed JSON, missing build completion and unexpected compiler errors are rejected. This is a genuine external-tool executable integration, yet the fixtures are designed by our project and are NOT evidence of external maintainer adoption or savings. Clippy code and the compiler are unchanged.
