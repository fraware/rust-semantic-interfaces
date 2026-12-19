# Compatibility Kit v0.1 — first user-facing artifact

**Private research decision · 19 December 2026.**

## Why this artifact exists

The project North Star is to make independently developed Rust tools easier to create, validate, and maintain as the compiler evolves, while minimizing additional shared compiler infrastructure. Prior P0–P9 work established selected Kani lookup behavior, source version comparisons, a source-grounded raw-name defect and repair, and independently checked evidence. Those experiments did not deliver an installable workflow for a new tool author.

The first user-facing artifact is therefore a **task-relative semantic compatibility runner**, with a strict consumer-output protocol, executable CLI, source and toolchain fingerprints, failure classification, and a second read-only artifact verifier.

It does **not** export new Rust semantics, invent a trait solver, replace rustc_public, infer an oracle from a source program, or certify an arbitrary analyzer as correct. It turns *the consumer's explicit oracle* and executable checks into reproducible, meaningfully classified compatibility evidence.

Source: [compatkit/](../compatkit/). Onboarding: [compatkit/README.md](../compatkit/README.md).

## User operation

A tool maintainer supplies a small JSON manifest with at least two Rust toolchains and one actual analyzer command. The command emits one JSON object with the decisions it established and an explicit set of unsupported decision keys. The manifest declares exact expected decisions and optionally compiler commit SHA pins, a build command and named source files whose hashes are observed and checked for mutation.

The kit:

1. Validates all manifest fields, IDs, paths and declared source hashes.
2. Selects each Rust toolchain using rustup's RUSTUP_TOOLCHAIN, calls rustc -vV and rejects mismatched pinned compiler identities.
3. Runs an optional build command, once per compiler variant, then executes the exact same registered analyzer cases.
4. Preserves raw stdout/stderr with SHA-256, command arrays, exit codes, toolchain hashes and exact decision outputs.
5. Separates semantic regressions, explicit missing semantic information, build failures, process errors, timeouts, malformed JSON output and compiler pin failures. Unexecuted tests are blocked, never classified as passing.
6. Compares every result against the user-provided semantic oracle *and* reports cross-version observation equality separately. Two identically wrong responses are still regressions.
7. Records a self-contained manifest copy and each named immutable source input SHA; a declared input changed during execution invalidates the run.
8. Produces a concise report.md, a detailed report.json, and original logs. The independent verify command hashes the preserved evidence and independently reconstructs outcome classifications.

Running the kit requires **trusting the manifest's commands**. It executes argument arrays directly with no shell interpolation. It is local, sends nothing to a hosted application, and cannot prevent a trusted command from making its own network requests or reading secrets. Users must review their manifests and treat the evidence bundle as potentially sensitive.

## Working entry points

From the repository root, with Python 3.11+ and rustup installed:

~~~bash
python3 -m compatkit check compatkit/examples/smoke.json --out /tmp/compat-smoke-001
python3 -m compatkit verify /tmp/compat-smoke-001
~~~

For distinct, exact compiler revisions:

~~~bash
rustup toolchain install nightly-2026-11-23 --profile minimal
rustup toolchain install nightly-2026-12-18 --profile minimal
python3 -m compatkit check compatkit/examples/pinned-nightlies.json --out /tmp/compat-pinned-001
python3 -m compatkit verify /tmp/compat-pinned-001
~~~

The example compiles and executes a trusted Rust trait-dispatch fixture with equal raw-identifier names in distinct traits and a Unicode-named method. It is a **real Rust compilation smoke test** and demonstrates the kit, not independent rustc_public analysis or externally demonstrated adoption.

An optional isolated Python package installation is supported through pyproject.toml and the rust-semantic-compat console entry point.

## Acceptance and negative controls

The original runner was first validated with 31 executable tests and a real stable Rust smoke fixture in [CI 50522520335](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50522520335).

A second controlled run [50522909014](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50522909014) passed 35 source and result tests plus smoke execution on **distinct pinned rustc nightly commits**:
- nightly-2026-11-23: 137d1d49458b73b7b85d2c1599d8730886d65e47.
- nightly-2026-12-18: 78147363537551730187a46a130ed2bc2b08a8bd.

Both returned the frozen fixture's expected runtime method outputs. This is cross-version **smoke parity**, not evidence about the maintenance behavior of Kani or another independent analysis.

Final [CI 50523340539](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50523340539) passed 46 executable source, semantic, subprocess and evidence mutation controls; a stable Rust compilation smoke, the exact two-nightly Rust comparison, local raw-log replay of both smoke runs, and isolated installation of the CLI package. The two-nightly evidence was retained in artifact 17323828084 (provider-advertised ZIP SHA-256 ec97c7eb918c87409ecb08c962f8ed20c9ed9c4563be32dd7af128fa1483edb9); the stable smoke artifact is 17324231195 (SHA-256 11df310f8534af6427f9ea02b1c23dad100fbe0f24067107d359e18d47060d8a). These hashes describe original GitHub Actions artifact bytes as advertised by GitHub at completion; independent durable Git-backed transfer is a separate step.

The read-only verify operation checks the original manifest SHA and compiler/case logs individually. It cannot authenticate evidence against an adversary who can rewrite the entire bundle, independently validate source code that was not archived, prove compiler soundness or substitute for executing a new compiler version.

## Criteria to call this usable

1. A developer unfamiliar with P0–P9 follows the quickstart and gets one passing report, plus an independent verification outcome.
2. The same developer can replace the smoke adapter with an existing analysis command, supply their own known semantic oracle, and obtain an actionable report under two compiler revisions.
3. Real semantic errors, unsupported facts and build failures are separated and remain observable in machine-readable outputs.
4. The value exceeds onboarding and maintenance costs for at least one independently motivated existing Rust tool workflow.

Criteria 1 and the local execution machinery have controlled test evidence; criteria 2–4 **do not yet have evidence of external usability or reduced maintenance**. No outside maintainer endorsement is claimed, and private engineering acceptance belongs to the project.

## Next execution decision

**Run a genuinely existing analysis against two real toolchain revisions.** Prefer an existing, self-contained Kani semantic/CBMC case first because we possess exact source and proof oracles, then repeat against a different maintained codebase (e.g. Charon or a Dylint consumer) to determine whether the interface needs significant adaptation. The existing P0–P9 proof corpus must not be relabeled as independent product adoption.

For the next pilot, record the number of adapter lines, manual installation steps, actual time to first useful report, any required privileged operations, false positives, unclassified cases, and diagnosed regression value. If other existing tools perform the same operation with less user effort, reuse or contribute to their ecosystem when appropriately authorized instead of expanding a competing framework.

Keep all changes private and do not touch the frozen provider candidate or main. Upstream submission and public distribution need separate human policy/licensing decisions.


## P10 actual native tool integration (19 December)

[Clippy](../integrations/clippy/README.md) and [Kani](../integrations/kani/README.md) are the first two actual Rust analysis tools executed through the compatibility kit after v0.1. Clippy's generic adapter takes a real Cargo manifest and lint code; its native JSON diagnostics were matched on both pinned compilers, with a deliberate source change independently detected as a semantic regression. Kani built source-pinned stock upstream code and CBMC 6.11.0, then checked seven genuine proof obligations per compiler, including one expected failed assertion. Final successful CIs are [Clippy 50526592571](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50526592571) and [Kani 50525964334](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50525964334). All original failed adapter iterations remain archived. This is a more useful validation of the kit's common protocol, while no independent maintainer adoption or labor-saving result has been observed. [P10 detailed record](COMPATIBILITY_KIT_P10_CONSUMERS.md).
