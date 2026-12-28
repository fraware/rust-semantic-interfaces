# Real stock Kani + CBMC compatibility consumer pilot

This user-side adapter builds stock Kani at two exact pinned Git revisions, then runs seven native upstream Kani proof harnesses per version through the compatibility-kit schema. Six proofs are expected SUCCESSFUL and one intentionally mutated assertion is expected FAILED; both outcomes must contain individual checked properties.

This is the actual Kani tool, not a simulator, and the native verifier output is preserved on stderr in the kit evidence bundle. All original upstream fixture Git blobs, compiler revisions, dependency tree and CBMC 6.11.0 are checked. The December Kani source is an unmerged, previously known proposal and is NOT a prospectively selected landed upgrade.

This build workflow invokes Kani's Ubuntu CBMC installation script and downloads trusted pinned Kani source and Charon; run only in an authorized isolated environment. The build is substantial and needs nightly Rust compiler-development components, LLVM tools, source, CBMC and network access. The kit does not install these prerequisites for users.

Local example (in a controlled Ubuntu environment, Python 3.11+):

    rustup toolchain install nightly-2026-11-23 --profile minimal -c llvm-tools -c rustc-dev -c rust-src -c rustfmt
    rustup toolchain install nightly-2026-12-18 --profile minimal -c llvm-tools -c rustc-dev -c rust-src -c rustfmt
    python3 -m compatkit check integrations/kani/compatibility.json --out /tmp/compat-kani-pilot
    python3 -m compatkit verify /tmp/compat-kani-pilot

The project-owned fixture expectations are the oracle. Real proof verdicts are independently parsed from native Kani output. A FAILED proof from the intentionally false assertion is a valid semantic observation, not an accepted compiler crash. The trial demonstrates user-side adapter compatibility and reproducibility; it does not demonstrate previously unknown Kani behavior, independent external adoption, or reduced maintenance time.
