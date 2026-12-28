# Rust Semantic Compatibility Kit

Compare what a Rust tool reports across compiler revisions. Check each answer against an independent expectation and replay the recorded evidence offline.

[Quickstart](#run-the-trait-example) · [Write an adapter](#connect-your-tool) · [Research](https://github.com/fraware/rust-semantic-interfaces/blob/main/RESEARCH.md) · [CI](https://github.com/fraware/rust-semantic-interfaces/actions/workflows/ci.yml) · [Cite](https://github.com/fraware/rust-semantic-interfaces/blob/main/CITATION.cff)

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

The [fixture](https://github.com/fraware/rust-semantic-interfaces/blob/main/compatkit/examples/fixtures/trait_dispatch.rs) compiles and runs three calls, including a method named `café`. Both variants select the same stable compiler to check the installation. Look for this row in the report.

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

The [pinned manifest](https://github.com/fraware/rust-semantic-interfaces/blob/main/compatkit/examples/pinned-nightlies.json) specifies both compiler commits. The runner compares each with `rustc -vV` before executing the case. A missing compiler or a different commit blocks that variant.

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

A useful [contribution](https://github.com/fraware/rust-semantic-interfaces/blob/main/CONTRIBUTING.md) isolates one decision, explains the expected answer and includes a control that should fail. Run the source tests with simulated compilers in both Python modes.

```sh
python3 -m unittest discover -s compatkit/tests
python3 -O -m unittest discover -s compatkit/tests
```

For publications, cite the software using `CITATION.cff` and report the tested revision or archive digest. The standalone kit is distributed under the MIT License. See `LICENSE`. The [research archive](https://github.com/fraware/rust-semantic-interfaces/blob/main/RESEARCH.md) has separate provenance and is excluded from the kit packages.
