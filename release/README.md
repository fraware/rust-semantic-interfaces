# Rust Semantic Compatibility Kit

Compare the decisions of a Rust tool against an explicit expectation on each
configured toolchain. Inspect the original process logs when a result changes.

## First run

Use Linux, Python 3.11 or newer, and rustup with a stable compiler supporting
Rust 2024. From the extracted source directory run

```sh
rustup toolchain install stable --profile minimal
python3 -m venv .venv
.venv/bin/python -m pip install .
out=$(mktemp -d)
.venv/bin/rust-semantic-compat check compatkit/examples/smoke.json --out "$out/run"
cat "$out/run/report.md"
.venv/bin/rust-semantic-compat verify "$out/run"
```

The example compiles and runs a Rust program that calls three trait methods.
Expect two passing cases, one per configuration. Both select the same stable
compiler. This checks the installation. For a cross-version experiment install
the two dated toolchains in `compatkit/examples/pinned-nightlies.json` and
repeat with that file and a fresh output directory. The runner compares
`rustc -vV` with the registered commits.

## Connect a tool

Copy the smoke manifest and its inputs into a new directory. Assign a unique
ID to each variant. Set each case's `argv` to a trusted command relative to
the manifest directory. The runner sets `RUSTUP_TOOLCHAIN`. Ensure the command
actually honors it. Emit exactly one JSON object on stdout, for example

```json
{"schema_version":1,"decisions":{"target":"Alpha"},"unsupported":[]}
```

Set `expected.decisions` independently to the intended result. Register source
paths under `inputs` and add a lowercase SHA-256 digest in each `sha256` field
to pin their bytes. Include build scripts and relevant configuration.
The runner checks declared files at observation points. It does not infer a
complete dependency graph or detect every transient edit.

## Read the result

- `check` exits 0 on agreement, 1 for a failed report and 2 for setup or usage errors.
  Inspect `report.json` for toolchain, build, execution and decision outcomes.
- `verify` exits 0 for consistent evidence, including a faithfully recorded
  failure. Check the original report status separately. Replay checks recorded
  observations and logs. It neither reruns the compiler nor authenticates the
  archive. Preserve an independent copy of the expected manifest.
- Agreement covers only the specified cases. Keep existing verification enabled.
  Other CLI subcommands are experimental and outside this release's tested scope.

Run trusted manifests and programs only. Commands inherit your environment.
Reports include paths, arguments and raw logs. Review them before sharing.
The wheel includes example files under `compatkit/examples`. To run the source
tests use `python3 -m unittest discover -s compatkit/tests`. Unit tests use
simulated compilers. The smoke command above exercises real Rust.

## License

The Rust Semantic Compatibility Kit is distributed under the MIT License. See `LICENSE` in the source archive.
