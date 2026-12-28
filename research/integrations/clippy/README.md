# Clippy: a second real Rust tooling consumer

This adapter runs native Cargo Clippy with two controlled Cargo crates. One intentionally triggers the clippy::len_zero lint; the other is a negative control using is_empty(). The exact pinned Rust versions are November 23 and December 18, 2026.

From the repository root:

    rustup toolchain install nightly-2026-11-23 --profile minimal -c clippy
    rustup toolchain install nightly-2026-12-18 --profile minimal -c clippy
    python3 -m compatkit check integrations/clippy/compatibility.json --out /tmp/compat-clippy-pilot
    python3 -m compatkit verify /tmp/compat-clippy-pilot

The adapter records the original Cargo JSON diagnostic output on stderr, then emits one versioned compatibility decision record. Malformed JSON, missing build completion and unexpected compiler errors are rejected. This is a genuine external-tool executable integration, yet the fixtures are designed by our project and are NOT evidence of external maintainer adoption or savings. Clippy code and the compiler are unchanged.

## Reuse against your own Cargo project

The adapter now accepts any existing Cargo manifest path and selected Clippy
lint code (for example clippy::len_zero). To use it as an actual downstream
consumer in a Compatibility Kit manifest, supply an argv entry such as:

    ["python3", "probe.py", "/absolute/path/to/your/Cargo.toml", "clippy::len_zero"]

Its resulting semantic keys are clippy::len_zero.present and
clippy::len_zero.count. Specify the expected values in the kit manifest.
Declare every relevant Cargo source and configuration file in the kit's
inputs inventory; unlisted source dependencies are not automatically pinned.

The adapter counts **distinct original source locations per Cargo package**.
Cargo --all-targets may emit the same lint several times as separate library
and test compilations; those duplicate events do not represent multiple
source findings. Distinct locations and distinct packages remain distinct.
Every native diagnostic is still preserved in the process evidence log.

The adapter uses Cargo's offline mode and a fresh build directory per run,
so dependencies must already be locally available. It does not supply an
independent semantic oracle or establish lint suitability for your codebase.

## Diagnose a failed case

Run `python3 -m compatkit verify REPORT_DIR` then
`python3 integrations/native_audit.py clippy REPORT_DIR` from the repository
root. For the documented probe commands, clippy_findings lists each variant
and case with the registered lint and distinct package, file, line and column.
An empty sites list means no matching diagnostic was observed. Misspelled or
disabled lints also produce absent observations. Include a known positive
control. See the [downstream comparison](../../docs/P11_DOWNSTREAM.md).

## Check whether the pinned Clippy release knows the selected lint

Use this form in the manifest to request a registry check.

    ["python3", "probe.py", "--require-lint", "crate/Cargo.toml", "clippy::manual_is_multiple_of"]

The probe first runs clippy-driver -W help in the selected environment.
An absent individual lint yields coverage_gap and skips Cargo. Unrecognized
driver output is an execution failure. Replay with both verification commands
above. The registered field is null for historical commands, false for
unavailable lints and true for a recognized lint. Registration alone says
nothing about local suppression, feature selection or applicability.
Keep native CI for unrelated diagnostics. See [P12](../../docs/P12_RESULTS.md).
