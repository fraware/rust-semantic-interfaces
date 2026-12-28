# P17 | Full downstream evaluation protocol

Freeze the P16 product at eaac6e3225c9900bb3b79ded62250de620d516d6.
Use the complete parent checkouts in [cases.json](../integrations/p17/cases.json).
Selection is purposive from September 2025 Clippy maintenance commits with
committed lockfiles. Cover a variable divisor, a workspace and multiple
sites. Expect structural refusals. Keep all attempts, including failed
installations and unresolved tests. Do not repair the kit during evaluation.

Question for both workflows on Linux with default features and all Cargo
targets including workspace members where applicable. Did the selected
lint emerge on moving from 1.89.0 to 1.90.0, did Clippy apply the historical
Rust change, and do the existing executable tests support that edit?
Scope excludes doctests, other targets and project-specific CI stages.
Use upstream Rust hunks as edit reference, never as proof of correctness.
Require a clean baseline, a changed source matching the historical Rust
diff, removal of the targeted warning and a matching nonempty inventory
of executed tests. Record pass or reproducible failure. Treat any missing
condition as unresolved. Judge a kit answer against the independent native
result. Refusal provides no decision. Neither workflow establishes equivalence.

Measure machine wall time with a monotonic clock. Charge both arms the
same checkout, Rust provisioning, locked fetch, configuration and transition
diagnosis. Add kit installation only to the assisted arm. Use separate
build directories. Native runs Cargo fix, one original and one edited
suite. The installed kit includes repeated tests and its own diagnosis.
Charge post-edit lint validation to both when applicable. Distinguish
grading work from decision costs. Retain all costs through failure. Single
paired runs, alternating arm order, shared dependency cache. Record human
time as unavailable. Never interpret CPU or command counts as labor.
Bound individual commands and keep partial logs on timeout.

After scoring, probe the DataProf zero interval separately with a positive
interval control. Do not credit added observations to the existing suite.
A changed outcome outside the suite triggers review of input validity.
Keep native CI as default unless the kit matches native coverage, produces
no false clean decisions and reduces measured end-to-end costs. Human
savings need an independent first-exposure trial.

## Documented retry and supplementary compiler observation

The first Hardlock run stopped on Cargo exit 101 with only the target
diagnostic. Keep that cost. On repeat, proceed on that exit only for
1.90 with at least one selected site and every error coded as the target.
Run all three again and report attempts separately. On exact edits, also
check original and edited workspace libraries with Rust 1.86 and 1.87
in separate directories before adding any tests. Attribute breakage only
when original succeeds and diagnostics localize to the edited API.
This supplementary experiment carries its own clock and implies no project
support policy.
