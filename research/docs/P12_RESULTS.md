# P12 | When the suggested fix breaks an older Rust release

21 December 2026 · Private historical study · [Frozen protocol](P12_PROTOCOL.md)

## Decision for maintainers

For the isolated median function, keep the modulo expression and declare
`rust-version = "1.86"` in the package manifest if 1.86 really is the
supported floor. Check the floor in CI. Keep native Clippy with warnings
denied. Use the kit's optional registry check when comparing the availability
of a particular lint across releases. We have no measured human time saving
and recommend no broad rollout on the strength of this case.

The [upstream fix](https://github.com/sipemu/anofox-regression/commit/19778ac598607fba7cfcfefa0cea3417e23ca5c0)
documents a downstream build failure. We extracted median_in_place verbatim
from each pinned release, added a dead-code allowance outside it and compiled
the isolated function. The original workspace has a separate argmin dependency
issue. Declaring 1.86 for that whole workspace would need separate validation.
This Linux replay excludes the original Emscripten environment.

## What failed

| Rust source | 1.86 | 1.87 |
|---|---|---|
| 0.5.6 method call | E0658 | compiled |
| 0.5.7 modulo and local lint allowance | compiled | compiled |
| Output of Clippy 1.90 automatic fix on exposed copy | E0658 | compiled |

The diagnostic experiment removes only the scoped allowance from 0.5.7.
The resulting source stays fixed across releases. The upstream repair
motivates this counterfactual. The experiment establishes the effect of
running the automatic fix here. It does not establish how the original
author introduced the method call.

| Input | Native 1.89 with -D warnings | Native 1.90 with -D warnings |
|---|---|---|
| Exposed modulo | pass | manual_is_multiple_of at src/lib.rs:6:8 |
| Upstream allowance | unknown_lints | pass |
| Exposed modulo with declared minimum | pass | pass |

The registered lint appeared on 1.90. Its absence on 1.89 is supported by
both the registry source and the actual driver. The warning on the exposed
copy is expected evolution of Clippy. The kit label semantic_regression
describes the failure of our zero-finding contract. It implies no Clippy defect.

## What each tool contributed

Native CI caught both failing builds. The original kit matched the selected
lint locations in all six cells and marked five cells as passing. That included
the 1.89 allowance case that failed native CI for a different diagnostic.
A single-lint contract omits unrelated warnings. Keeping the native gate
is essential.

Following this observation, the opt-in [registry check](../integrations/clippy/README.md)
classifies all three older cells as coverage_gap. It skips Cargo when the
lint is unavailable. On 1.90 it reports one contract violation and two passes.
The independent parser checks archived driver output and diagnostic locations.
Registration alone establishes neither lint activation nor adequate source
coverage. The minimum-version builds, automatic fix replay and repair
comparison belong to the experiment harness. The kit alone does not propose
the repair.

## Cost and reproducibility

The [first attempt](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50781591849)
failed when rustc attempted to create metadata under /dev. The harness now
uses a writable output. In the [first completed run](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50781793748)
the standard kit took a median additional 0.393 s per six-cell matrix.
The [registry validation run](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50781978129)
measured the following seconds, with registry checks outside the series.

| Order | Native | Standard kit with both replays | Added |
|---|---:|---:|---:|
| Native first | 0.662 | 1.251 | 0.589 |
| Kit first | 0.707 | 1.238 | 0.531 |
| Native first | 0.656 | 1.244 | 0.587 |
| Kit first | 0.659 | 1.241 | 0.582 |

Median paired increment 0.585 s. Timings sum subprocess wall times, exclude
common setup, outer harness parsing and human work, and use fresh build targets.
The policies differ. Native denies all warnings. The kit observes one lint and
verifies evidence. Four repetitions on one machine characterize that job only.
The augmented trial would add the strict workflow to native CI. These paired
differences are **not** its total incremental cost.

[Registry run ZIP](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50781978129/artifacts/17428378806)
has GitHub-reported SHA-256 `2e50c023da0de3be66130b1e40250f956638925cd133bafaf64dd49222f9dec6`.
Actions retention applies. The [final pilot run](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50782175240) passed the Cargo floor check,
odd and even median tests and both trial views. Median paired increment was
0.571 s. Use the latest [workflow](../.github/workflows/p12.yml)
for the participant packet checks and minimum-version Cargo check.
From a clean repository root with Python 3.11+ and rustup on Linux:

```bash
for pin in 1.86.0 1.87.0 1.89.0 1.90.0; do
  rustup toolchain install "$pin" --profile minimal -c clippy
done
for tag in v0.5.6 v0.5.7; do
  git clone --branch "$tag" --depth 1 https://github.com/sipemu/anofox-regression.git "$tag"
done
python3 integrations/clippy/history/replay.py
python3 -m compatkit verify p12-evidence/strict
python3 integrations/native_audit.py clippy p12-evidence/strict
```

The harness checks both tag commits and all compiler identities. Use a fresh
output directory on each run. Logs contain local paths and upstream source.

## Human study status

Zero participants. [Facilitator instructions](P12_TRIAL.md) describe a timed
diagnosis pilot. The next decision depends on first-exposure evidence. Keep
the prospective Kani transition and frozen compiler surface separate.
