# P11 | Does a downstream maintainer learn more from the kit?

21 December 2026 · Private, internally evaluated comparison

## Decision

Use native Clippy for a one-off warning. Use the kit when a team wants a
reviewable, repeatable decision across compiler pins, including an independently
replayable explanation of a failed expectation. A lint count alone misses
a warning that moves to another site. The native audit now returns primary
locations for inspection. The kit's pass criterion still compares count and
presence only.

## Experiment

We selected [rust-lang/rustc-hash 2.1.5](https://github.com/rust-lang/rustc-hash/blob/d4175cea6c42a3babe22c925799e6adbfb0b0bae/src/lib.rs#L279)
for a branch in its short-input path. The code checks a previously computed
length. In a separate copy we substituted `bytes.len() > 0` for `len > 0`.
Both express the same condition here. The registered lint policy expects
zero `clippy::len_zero` findings on each input. This is our policy. The upstream
project supplied neither the policy nor a request for this change.

[First run](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50779130655)
used the existing probe and native auditor unchanged. Each cell below involved
a direct Cargo invocation and a separate kit invocation with fresh target
directories. Both ran offline with all default-feature targets after a shared
fetch. The direct invocation added --locked. The kit checked source and lockfile
hashes for changes. Dependency resolution during setup depends on the registry
at run time. Inspect the archived lockfile when comparing runs.

| Rust nightly | Original | Changed copy |
|---|---|---|
| 2026-11-23 | 0 sites, pass | src/lib.rs:279:19, semantic_regression |
| 2026-12-18 | 0 sites, pass | src/lib.rs:279:19, semantic_regression |

All four direct Clippy processes exited zero. The kit returned one for the
combined report. Both evidence checks returned zero. The workflow accepts
only the intended two failures with both controls intact. The direct baseline
already contained each location. A native CI rule denying this lint would
also flag it. There was no compiler-induced change, observed false alarm
or unresolved decision in these four cells. Repeated pins on the same
source change provide one intervention, not independent samples of lint quality.

## Effort and limits

The [first job log](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50779130655/job/156700705553)
records 0.378 s for Cargo setup, 0.623 s summed over four direct Clippy
calls, 0.977 s for the kit check and 0.104 s for both replays together.
The additional 0.458 s compares the checked workflow to direct commands
alone. It excludes toolchain installation, common setup, direct JSON analysis,
and human review. Direct ran first. Clock noise, registry state and warm
caches limit this observation to one job.

The initial comparison added 141 Python lines and 37 workflow lines to
prepare two copies, run the baseline, construct the manifest and check the
result. Zero changes to the upstream checkout, kit core or probe. The
evaluation harness is an engineering cost, distinct from user configuration.
A maintainer would register one lint policy and two toolchain pins for one
source tree. Native diagnosis needs the original warning. Kit diagnosis needs
the failed case, then its native location. No human diagnosis time was measured.

## Replay

Install both nightlies with Clippy as in [the adapter guide](../integrations/clippy/README.md).
Use a fresh directory at the repository root for each run. The script expects
an absent downstream-evidence directory and a clean upstream checkout.
Cargo executes project build code. Use an isolated environment.

```bash
git clone https://github.com/rust-lang/rustc-hash.git upstream
git -C upstream checkout --detach d4175cea6c42a3babe22c925799e6adbfb0b0bae
python3 integrations/clippy/downstream.py
python3 -m compatkit verify downstream-evidence/report
python3 integrations/native_audit.py clippy downstream-evidence/report
```

[First evidence ZIP](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50779130655/artifacts/17428086643)
has GitHub-reported SHA-256 `483f10a64e2da74359c459809d277438469f8564493398701f7204b32f9d2fc0`.
Use the report subdirectory for replay. Actions artifacts expire.

[Second run](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50779319722)
passed 21 audit tests and matched the auditor's reported locations to direct
Clippy for all four cells. Direct execution totaled 0.429 s versus 0.829 s
for the kit with replays. The [updated evidence ZIP](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50779319722/artifacts/17428083841)
has GitHub-reported SHA-256 `8e4963cd2819ce579be513cb36810c798952f934a9094d3e63d3e4972ef5ca43`.
The auditor now reads the lint from the recorded probe arguments. A separate
unit test exercises a different lint with constructed diagnostics. These
live runs both use len_zero.

## Next decision

Test an unchanged upstream source across a documented historical Clippy
transition. Predeclare the expected locations from an independent upstream
regression test or fix. Compare to native CI with the selected lint denied.
Measure time to the correct file, line and explanation, including setup
and false leads. Keep this retrospective study separate from the prospective
Kani protocol. Stop expansion if the extra evidence leaves diagnosis and
review no better than native CI.
