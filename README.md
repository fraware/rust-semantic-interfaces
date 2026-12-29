# Rust Semantic Compatibility Kit

Compare what a Rust tool reports across compiler revisions. Check each answer against an independent expectation and replay the recorded evidence offline.

[Cargo and Clippy](#check-a-cargo-workspace) · [Action](#github-action) · [Compiler comparison](#will-my-library-compile-on-both-releases) · [Quickstart](#run-the-trait-example) · [Adapter protocol](#connect-your-tool) · [Evidence](#interpret-the-evidence) · [Contributing](CONTRIBUTING.md) · [Roadmap](https://github.com/fraware/rust-semantic-interfaces/blob/main/ROADMAP.md) · [Citation](CITATION.cff)

## A clone that Clippy said to remove

[Clippy report 10870](https://github.com/rust-lang/rust-clippy/issues/10870)
suggests a useful test. One branch clones a label. Later code reads both labels.
Removing the clone moves the original value before its last use.

| Rust release | Cargo check | Clippy `redundant_clone` | Compile after removing the clone |
| --- | --- | --- | --- |
| 1.69.0 | Pass | Silent | E0382 |
| 1.70.0 | Pass | Flags the clone | E0382 |
| 1.91.0 | Pass | Silent | E0382 |

[Reproduce the experiment](https://github.com/fraware/rust-semantic-interfaces/tree/main/benchmark#clippy-and-a-necessary-clone).
The edit fails on every sampled compiler. That independent check tells us why
the lint matters here. Cargo accepts the original program throughout.

## Reproduce the research

| Question | Experiment |
| --- | --- |
| When does a rewrite release a resource early? | [Channel closure, discovered contracts and Lean proofs](https://github.com/fraware/rust-semantic-interfaces/blob/main/benchmark/RESOURCES.md) |
| What happens in a real downstream module? | [Concrete iterator type mismatch](https://github.com/fraware/rust-semantic-interfaces/blob/main/benchmark/DOWNSTREAM.md) |
| Can an automatic Clippy fix change ownership? | [Rc and Arc example, native replay and Lean model](https://github.com/fraware/rust-semantic-interfaces/blob/main/benchmark/OWNERSHIP.md) |
| Can an omitted observation change a decision? | [Counterexamples and Lean proofs](https://github.com/fraware/rust-semantic-interfaces/blob/main/benchmark/REFINEMENT.md) |
| What did Cargo, tests and Clippy miss? | [Downstream migrations, suggested edits and review burden](https://github.com/fraware/rust-semantic-interfaces/blob/main/benchmark/STUDY.md) |
| Does broader input coverage help beyond existing tests? | [Matched comparison with Cargo](https://github.com/fraware/rust-semantic-interfaces/blob/main/benchmark/COVERAGE.md) |
| How do we measure reviewer time and missed actions? | [Local timing pilot](https://github.com/fraware/rust-semantic-interfaces/blob/main/benchmark/STUDY.md#local-timing-pilot) |
| What will be measured on the next release? | [Frozen prospective protocol](https://github.com/fraware/rust-semantic-interfaces/blob/main/benchmark/PROSPECTIVE.md) |
| Which regressions have been reproduced? | [25-report register](https://github.com/fraware/rust-semantic-interfaces/blob/main/benchmark/REGISTER.md) |
| Which warnings changed? | [40 Clippy reports across 10 releases](https://github.com/fraware/rust-semantic-interfaces/blob/main/benchmark/CLIPPY.md) |
| Which nightly first accepted an overflowing literal? | [Bisection and reduction](https://github.com/fraware/rust-semantic-interfaces/tree/main/benchmark#localize-a-compiler-disagreement) |
| Does a machine edit preserve a tested behavior? | [Matched edit trials](https://github.com/fraware/rust-semantic-interfaces/tree/main/benchmark#validate-a-suggested-edit) |
| What does agreement miss? | [Five version interfaces and controlled errors](https://github.com/fraware/rust-semantic-interfaces/tree/main/benchmark#five-project-comparison) |
| Which observations suffice on a finite table? | [Contract discovery and counterexamples](https://github.com/fraware/rust-semantic-interfaces/tree/main/benchmark#finite-observation-contracts) |

## Check a Cargo workspace

Use a trusted, self-contained workspace with a root `Cargo.lock`. Install both
Rust versions and their Clippy components first. Pre-fetch dependencies for each
version. The check runs offline and leaves the original tree untouched.

```bash
for version in 1.80.0 1.81.0; do
  rustup toolchain install "$version" --profile minimal --component clippy
done
out=$(mktemp -d)
python3 -m compatkit workspace /path/to/Cargo.toml \
  --before 1.80.0 --after 1.81.0 --lint clippy::needless_return --out "$out/trial"
python3 -m compatkit verify "$out/trial/report"
```

Omit `--lint` for Cargo alone. Each variant runs `cargo check --workspace --all-targets`
with default features. With a lint, a separate Clippy invocation checks workspace
members using `--no-deps` and `--force-warn`. The contract expects successful builds
and zero findings for the selected individual lint. It records member, target,
diagnostic code, source file, line and column. The same finding on both versions
fails both checks. A moved source line also changes the observation.

Read `report/report.md` first. For incomplete observations inspect the per-case
stderr logs. Unknown lints, missing dependencies and missing tools fail the run.
Offline replay verifies adapter records. It does not recompute the adapter’s
interpretation of Cargo diagnostics.

Use a fresh output directory outside the workspace. Each command copies ordinary
files, including untracked files, to temporary storage and checks a hashed inventory.
Root Git state and build output are excluded. Symlinks and external path dependencies
are outside the supported scope. Build scripts and procedural macros execute with
your environment. Cargo offline mode does not isolate those programs. Review the
inventory and logs before sharing them.

## GitHub Action

On a trusted Linux runner with Python 3.11+, checkout first and install the two Rust
toolchains with Clippy. Use read-only repository permissions and disable checkout
credential persistence. Add this step after dependencies are available locally.

```yaml
- name: Compare workspace decisions
  id: compat
  uses: fraware/rust-semantic-interfaces@2a62d0fd852c69e61890f50b785870ecb0142874
  with:
    manifest: Cargo.toml
    before: '1.80.0'
    after: '1.81.0'
    lint: clippy::needless_return
```

The Action verifies the evidence, writes a summary and propagates the check status.
The `report` output points to the runner-local directory. There is no automatic
artifact upload. Summaries include source locations. Use trusted code and avoid
privileged workflows for external contributions.

[Historical benchmark](https://github.com/fraware/rust-semantic-interfaces/tree/main/benchmark)
includes compiler changes, reversals and inconclusive examples. Its baseline
records historical behavior, including known mistakes.

## Will my library compile on both releases?

From a checkout of `main` on Linux, use Python 3.11+ and rustup.
This example tests a real change in library availability.
[Rust 1.81 stabilized `core::error::Error`](https://blog.rust-lang.org/2024/09/05/Rust-1.81.0/).
A library promising support for 1.80 needs to account for that boundary.

```sh
for version in 1.80.0 1.81.0; do rustup toolchain install "$version" --profile minimal; done
work=$(mktemp -d)
printf '%s\n' '#![no_std]' 'pub fn describe(_: &dyn core::error::Error) {}' > "$work/lib.rs"
status=0
python3 -m compatkit compare "$work/lib.rs" --before 1.80.0 --after 1.81.0 --out "$work/trial" || status=$?
test "$status" -eq 1
cat "$work/trial/report/report.md"
python3 -m compatkit verify "$work/trial/report"
```

| Rust | Expected | Observed |
| --- | --- | --- |
| 1.80.0 | Accepted | Rejected with E0658 |
| 1.81.0 | Accepted | Accepted |

The check exits 1 because the library misses its assumed minimum version. The
`semantic_regression` label marks an expectation mismatch. Here the newer
compiler adds support. Replay succeeds when the evidence records the mismatch faithfully.

Try your own trusted, self-contained library by substituting its path and two installed
toolchains. Experimental `compare` snapshots the source as `lib.rs` alongside a
hashed adapter and a reusable `check.json`. It runs `rustc --emit=metadata` in
edition 2021 by default. Select another edition with `--edition`. It checks
acceptance and distinct error codes. It skips Cargo dependencies, linking and
execution. Missing modules or relative includes invalidate the single-file assumption.
Inspect stderr for process failures and uncoded diagnostics. Different toolchain
labels sometimes resolve to one compiler, which the report flags.

## Two compilers agree. Are they right?

Two traits on the same Rust type define a method called `r#async`. Calling it through `Alpha` should return `11`. Calling it through `Beta` should return `23`. If an analyzer resolves both calls to `Beta` on every compiler you try, comparing one run with the next will miss the mistake.

The kit records **agreement across runs** and **agreement with the expected answer** separately. For the call through `Alpha`, these three hypothetical results lead to different conclusions.

| Compiler A | Compiler B | Compared with each other | Compared with the expected 11 |
| ---: | ---: | --- | --- |
| 11 | 11 | Same | Both pass |
| 11 | 23 | Different | Only B fails |
| 23 | 23 | Same | Both fail |

A mismatch identifies a decision to investigate. The cause might be the tool, the compiler, the environment or the expectation itself.

## Run the trait example

Start in the source directory on Linux with Python 3.11+ and rustup. Run the examples in one shell. No Python dependencies are needed for the CLI.

```sh
rustup toolchain install stable --profile minimal
out=$(mktemp -d)
python3 -m compatkit check compatkit/examples/smoke.json --out "$out/smoke"
cat "$out/smoke/report.md"
python3 -m compatkit verify "$out/smoke"
```

The [fixture](compatkit/examples/fixtures/trait_dispatch.rs) compiles and runs three calls, including a method named `café`. Both variants select the same stable compiler to check the installation. Look for this row in the report.

| Case | stable-a | stable-b | Cross-variant observation |
| --- | --- | --- | --- |
| qualified-trait-methods | pass | pass | same_observed |

### Make both checks fail

Keep the program fixed and deliberately change one expected return value from `11` to `99` in a temporary copy.

```sh
cp -R compatkit/examples "$out/control"
python3 - "$out/control/smoke.json" <<'PY'
import json, pathlib, sys
path = pathlib.Path(sys.argv[1])
plan = json.loads(path.read_text())
plan["cases"][0]["expected"]["decisions"]["Alpha::r#async"] = 99
path.write_text(json.dumps(plan))
PY
status=0
python3 -m compatkit check "$out/control/smoke.json" --out "$out/wrong" || status=$?
test "$status" -eq 1
cat "$out/wrong/report.md"
python3 -m compatkit verify "$out/wrong"
```

Both variants still return `11`. The report now shows `semantic_regression` twice alongside `same_observed`. Replay returns `"verified": true` and `"result": "fail"`. The evidence faithfully records a failed check. Here we know the expectation caused it.

### Compare two compiler revisions

```sh
rustup toolchain install nightly-2026-11-23 nightly-2026-12-18 --profile minimal
python3 -m compatkit check compatkit/examples/pinned-nightlies.json --out "$out/pinned"
python3 -m compatkit verify "$out/pinned"
```

The [pinned manifest](compatkit/examples/pinned-nightlies.json) specifies both compiler commits. The runner compares each with `rustc -vV` before executing the case. A missing compiler or a different commit blocks that variant.

## Connect your tool

The example measures runtime values. To study a resolver, linter or verifier, have an adapter report the tool's own decisions.

1. Copy `compatkit/examples/smoke.json` and its inputs into a new directory. Give each variant a unique ID. Replace the case's `argv` with the adapter command.
2. Choose stable identifiers for observations. Record the expected mapping under `expected.decisions` independently of the output under test.
3. Emit exactly one JSON object on stdout. Send diagnostics to stderr. For example, a resolver might report the chosen method for a call site.

```json
{"schema_version":1,"decisions":{"call_1":"Alpha::r#async"},"unsupported":[]}
```

List unsupported decision keys in `unsupported` and omit them from `decisions`. Use integers, strings, booleans, null, arrays or objects. Floating-point decisions are excluded.

The runner starts commands in the manifest directory with `RUSTUP_TOOLCHAIN` set. Confirm that your adapter honors that selection. **Run only trusted manifests and programs.** They inherit your environment. Review paths, arguments and raw logs before sharing results.

## Interpret the evidence

| Question | Where to look |
| --- | --- |
| Which decision failed? | `report.md` lists cases and changed keys. |
| What did each variant report? | `report.json` records decisions, compiler commits, process outcomes and comparisons. |
| What did the command emit? | `logs/` contains the original stdout and stderr. |
| Are the records consistent? | Run `python3 -m compatkit verify` on the report directory. |

In CI, gate compatibility on `check`. It exits 0 for agreement, 1 for a failed report and 2 for setup or usage errors. Use a fresh output directory for each run. A successful `verify` checks internal consistency. It neither reruns the compiler nor authenticates the archive.

For a reproducible study, retain the original manifest independently. Pin compiler commits and record the host, dependency lockfiles and tool versions. Register source files, configuration and build scripts under `inputs` with lowercase SHA-256 digests in `sha256`. Preserve the source separately. The runner checks declared files at observation points and misses undeclared dependencies or transient changes. Conclusions extend only to the registered observations.

## Install, contribute and cite

From the source root, run `python3 -m venv .venv` and `.venv/bin/python -m pip install .`. The installed command is `.venv/bin/rust-semantic-compat`. Version 0.1.0 supports `check` and `verify`. Other subcommands are experimental.

A useful [contribution](CONTRIBUTING.md) isolates one decision, explains the expected answer and includes a control that should fail. Run the source tests with simulated compilers in both Python modes.

```sh
python3 -m unittest discover -s compatkit/tests
python3 -O -m unittest discover -s compatkit/tests
```

For publications, cite the software using `CITATION.cff` and report the tested revision or archive digest. The standalone kit is distributed under the MIT License. See `LICENSE`.
