# Rust Semantic Compatibility Kit

**When two Rust toolchains agree, are they both right?**

Consider two traits that define a method named `r#async` on the same type.
The call through `Alpha` should return `11`. The call through `Beta` should
return `23`. A tool that confuses the two methods on every compiler revision
will look perfectly stable in a comparison of outputs alone.

The kit asks two questions about each case. Did the observed decisions change
across toolchains? Did each observation match the expectation you recorded
before the run? It keeps the answers separate.

| Expected | Toolchain A | Toolchain B | Interpretation |
| --- | --- | --- | --- |
| 11 | 11 | 11 | Both match |
| 11 | 11 | 23 | Only B differs from the expectation |
| 11 | 23 | 23 | Both agree and both fail the check |

These rows illustrate one decision. A mismatch warrants investigation of the
tool, the environment and the expectation itself.

[Research and experiments](RESEARCH.md) · [Roadmap](https://github.com/fraware/rust-semantic-interfaces/issues/2) · [Citation](CITATION.cff)

## Run the trait example

Use Linux with Python 3.11 or later and rustup. From the source root, run
the following commands in one shell. The kit uses the Python standard library.
The example compiles and executes Rust 2024 code.

```sh
rustup toolchain install stable --profile minimal
out=$(mktemp -d)
python3 -m compatkit check compatkit/examples/smoke.json --out "$out/smoke"
cat "$out/smoke/report.md"
python3 -m compatkit verify "$out/smoke"
```

Look for this row in the report.

| Case | stable-a | stable-b | Cross-variant observation |
| --- | --- | --- | --- |
| qualified-trait-methods | pass | pass | same_observed |

Both configurations deliberately select the same compiler. The example
checks the installation and three calls, including a Unicode method name.

## Compare two compiler revisions

The second manifest pins two compiler commits. The runner checks each
`rustc -vV` result before running the case. A missing toolchain or an
unexpected commit blocks the comparison.

```sh
rustup toolchain install nightly-2026-11-23 nightly-2026-12-18 --profile minimal
python3 -m compatkit check compatkit/examples/pinned-nightlies.json --out "$out/pinned"
python3 -m compatkit verify "$out/pinned"
```

The example measures return values from a compiled program. To study a
static analyzer, replace the example command with an adapter that reports
the analyzer's own decisions.

## Connect your tool

Start with `compatkit/examples/smoke.json`. Copy the manifest and its inputs
together. Give each variant a unique ID and set each case's `argv` to a
trusted command. The runner starts it in the manifest directory with
`RUSTUP_TOOLCHAIN` set. Check that the adapter honors that selection.

For example, a method resolver might write this single JSON object to stdout.
Send diagnostics to stderr.

```json
{"schema_version":1,"decisions":{"call_1":"Alpha::r#async"},"unsupported":[]}
```

Record the intended mapping under `expected.decisions` independently of the
tool output. Use stable case identifiers. Report unsupported observations
explicitly. Decision values support integers, strings, booleans, null,
arrays and objects. Floating-point values are excluded.

## Read and reproduce a result

| Question | Where to look |
| --- | --- |
| Which decision differed? | `report.md` lists failing cases and changed keys. |
| What did each variant observe? | `report.json` records expected and observed values, compiler commits and exit codes. |
| What did the tool emit? | `logs/` contains the original stdout and stderr. |
| Does the recorded result follow from the logs? | Run `python3 -m compatkit verify` on the report directory. |

**A failed check can have valid evidence.** `check` exits 0 for agreement,
1 for a failed report and 2 for setup or usage errors. `verify` exits 0
when replay succeeds, even for a recorded failure. It checks consistency
and does not rerun the compiler or establish who created the archive.

For a reproducible study, retain the original manifest independently. Pin
compiler commits and list source files, build scripts and configuration
under `inputs` with their lowercase SHA-256 digests in `sha256`. Record the
host, tool versions and dependency lockfiles. The kit checks declared files
at observation points. Undeclared dependencies and transient changes remain
outside that check. Agreement extends only to the registered observations.

Run trusted commands only. They inherit your environment. Review paths,
arguments and raw logs before sharing a report.

## Contribute a case

A useful example isolates one decision. Include the smallest source that
exhibits it, the reason for the expected answer and a control that should
fail. For a suspected regression, include both compiler commits and the
first differing decision. Keep private logs out of issue reports.

```sh
python3 -m unittest discover -s compatkit/tests
python3 -O -m unittest discover -s compatkit/tests
```

The unit tests use simulated compilers. CI also runs the Rust examples
and checks that an intentionally wrong expectation fails on both variants.

## Installation and citation

For an installed command, run `python3 -m venv .venv` followed by
`.venv/bin/python -m pip install .`. Use `.venv/bin/rust-semantic-compat`
in place of `python3 -m compatkit`. Version 0.1.0 focuses on `check` and
`verify`. Other subcommands are experimental.

For research use, cite the software using `CITATION.cff` and report the
exact revision or source archive digest alongside your results.
The standalone kit is distributed under the MIT License. See `LICENSE`.
The historical material under `research/` is separate from the kit. Consult
[the research guide](RESEARCH.md) for provenance and reproduction instructions.
