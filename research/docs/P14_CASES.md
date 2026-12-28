# P14 | Case lock

[Protocol](P14_PROTOCOL.md) · [Executable case data](../integrations/transfer/cases.json)

Search used GitHub commit queries for each replacement API plus MSRV and
fix, followed by review of the actual diffs. These are four selected downstream
decisions. They do not establish that Clippy caused the original edits.
We invert the historical direction to evaluate the risk of taking a newer
suggestion. Each reduction has its original expression on line 2. The CLI
receives only a standalone crate and release selections.

- [clippy::manual_div_ceil](https://api.github.com/repos/shivrajora/picodroid-rs/commits/4d2bd0671478c34a94910a6370b7c8bc77bf42a4) — Legacy pre-commit lint failure at a new API. The bounded tests omit overflow near usize::MAX. Minimum 1.70.0, supporting control 1.73.0.
- [clippy::io_other_error](https://api.github.com/repos/juanmaneo/crabnnb/commits/be5ecd60f111de07a2c0c80170f2d947ee977df6) — Maintainer reverted Error::other to restore the minimum. Minimum 1.70.0, supporting control 1.74.0.
- [clippy::manual_repeat_n](https://api.github.com/repos/nadabgfccvd/RustyDroid/commits/f775b1ea9fd3b7548cb09df3ed4a836acffbfc57) — Test-target E0658. Stand-in bytes replace the original VM values. Minimum 1.76.0, supporting control 1.82.0.
- [clippy::unnecessary_map_or](https://api.github.com/repos/alisonjenkins/pharos/commits/1009a9e2798336ce635f57f965c68ffd4c3c8ca7) — MSRV lint in a wasm build. Integer predicate replaces the UI callback. Minimum 1.80.0, supporting control 1.82.0.

All primary cases use Rust 1.70.0 as floor, 1.72.0 as earlier lint gate
and 1.90.0 as later gate. Also run the reported minima of 1.76.0 and
1.80.0 for the final two families. Set the earlier gate to the greater
of 1.72.0 and the chosen floor, including supporting controls.

Prediction for each primary is an available policy repair if the older
gate passes, the newer lint fires on line 2, the reference edit fails
at that expression on the floor and the manifest policy passes all checks.
Supporting controls must emit no patch, even if the earlier gate already
fails. Score refusal separately from a correct explicit diagnosis.
Additional controls combine the first two functions in one library and
use a clean identity function. Neither should produce a patch.
Behavior checks cover the examples in the case data. No claim of
equivalence outside them. No wrapper changes to improve P13 coverage.
