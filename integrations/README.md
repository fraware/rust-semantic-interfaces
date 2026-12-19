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
