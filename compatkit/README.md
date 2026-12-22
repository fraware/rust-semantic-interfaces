# Rust Semantic Compatibility Kit — private v0.1

**Goal:** allow a developer to determine whether their tool's *specified semantic
decisions* continue to match an explicit oracle across Rust compiler revisions,
and obtain a reproducible failure report.

This is a user-facing, preliminary compatibility runner, **not** a new Rust
compiler interface, a replacement for rustc_public, or a full proof of Rust
semantic correctness. Commands in manifests execute locally; only run trusted
manifests and consumer programs.

## Start here (Python 3.11+ and rustup)

From the repository root:

```bash
python3 -m compatkit check compatkit/examples/smoke.json --out /tmp/compat-smoke-001
cat /tmp/compat-smoke-001/report.md
python3 -m compatkit verify /tmp/compat-smoke-001
```

For a *real two-version compiler smoke test*, first install Rust nightly
2026-11-23 and nightly 2026-12-18 with rustup, then run:

```bash
python3 -m compatkit check compatkit/examples/pinned-nightlies.json \
  --out /tmp/compat-pinned-001
python3 -m compatkit verify /tmp/compat-pinned-001
```

The exact Rust compiler commit hashes are included in the manifest and
checked before compilation. This remains a method-dispatch smoke fixture,
not proof that an external analysis program has been migrated.

The example compiles and executes a real Rust program. It uses two deliberately
identical *stable* toolchain selections to validate the runner only. The report
calls out both that the channel is mutable and that this is **not** evidence
of evolution across compiler revisions.

Optionally, `python3 -m pip install .` installs
`rust-semantic-compat` as a command. No runtime Python dependencies beyond
the standard library. The package does not install Rust.

## Integrate an existing Rust analysis

The external consumer stays in control of its compiler API use and semantics.
Implement one executable command per test. Commands must write **exactly one**
UTF-8 JSON object to stdout:

```json
{
  "schema_version": 1,
  "decisions": {"trait-impl-target": "my_crate::Alpha::call"},
  "unsupported": []
}
```

Write diagnostics to stderr. If a necessary semantic fact is unavailable, emit
its key in `unsupported` and omit that key from `decisions`. The kit reports
a **coverage_gap** and exits nonzero; it never invents a fallback decision.

Create a manifest in the consumer's working directory:

```json
{
  "schema_version": 1,
  "project": "my-rust-analysis",
  "variants": [
    {
      "id": "before",
      "toolchain": "nightly-2026-11-23",
      "rustc_commit": "137d1d49458b73b7b85d2c1599d8730886d65e47"
    },
    {
      "id": "after",
      "toolchain": "nightly-2026-12-18",
      "rustc_commit": "78147363537551730187a46a130ed2bc2b08a8bd"
    }
  ],
  "build": ["cargo", "build", "--locked"],
  "inputs": [
    {"path": "Cargo.toml"},
    {"path": "Cargo.lock"},
    {"path": "src/main.rs"}
  ],
  "timeout_seconds": 180,
  "cases": [
    {
      "id": "trait-target",
      "argv": ["cargo", "run", "--quiet", "--", "fixtures/trait_target.rs"],
      "expected": {
        "decisions": {"trait-impl-target": "my_crate::Alpha::call"}
      }
    }
  ]
}
```

The commands above are *illustrative*, not a claim that a supplied third-party
consumer exists or runs on those two nightlies. Each variant sets
`RUSTUP_TOOLCHAIN` for rustup-dispatched `rustc` and `cargo`.
Install the appropriate Rust toolchains and components using rustup first.
An exact `rustc_commit` enforces compiler identity. Omitting it is allowed
for exploration and is explicitly reported as **unpinned**. A `build` command
is optional and runs once per variant before cases execute. All commands run
from the manifest's directory; they are argument arrays, **never shell strings**.

```bash
python3 -m compatkit check ./compatibility.json --out ./compat-results-001
```

Declare every source file whose bytes influence the analysis under `inputs`.
The runner records their exact SHA-256 values and rejects changes during
execution. An input may additionally specify `"sha256": "<64 lowercase hex
characters>"` to enforce a prior content pin. All paths are relative to the
manifest directory, must exist before execution, and cannot escape it. This
inventory is only as complete as the files the user declares; toolchain
dependencies and external build inputs still need separate control.

Files written: `manifest.json` (the exact immutable manifest copied into
the result bundle), `report.json`, `report.md`, and raw stdout/stderr logs for
each compiler probe, build, and case. Reports retain the exact plan SHA-256, declared source SHA-256 digests,
compiler commit fingerprints, command arrays, exit codes, stdout/stderr hashes,
semantic decisions and explicit unsupported keys. Use a **fresh output path**
for every run. Do not execute untrusted manifests or publish raw logs containing
private source, file paths, tokens, or proprietary data.

## Outcome classes and exit codes

| Result | Meaning |
|---|---|
| `pass` | Exact typed JSON decision keys and values match the declared oracle |
| `semantic_regression` | Successful consumer execution produced incorrect/missing/extra decisions |
| `coverage_gap` | Consumer explicitly reported unsupported semantic decisions |
| `protocol_error` | Consumer did not emit one valid, exact v1 JSON object |
| `execution_failure` / `timeout` | Consumer failed or exceeded its time budget |
| `build_failure` | Build failed; cases are marked blocked, not counted as passed/failed proofs |
| `toolchain_unavailable` / `toolchain_mismatch` | Compiler probe failed or had a different pinned commit |
| `same_observed`, `different_observed`, `inconclusive` | Cross-variant observation only; **never** a proof of correctness |

Run `python3 -m compatkit verify REPORT_DIRECTORY` to recheck original
raw compiler logs, command identities, full decision outcomes, recorded source
hash declarations, and aggregate statuses. This never reruns compiler commands
or needs the original source checkout. It **does not authenticate** a report
against an adversary who can rewrite the entire bundle, independently inspect
private source content, or prove that all transitive dependencies were pinned.
It refuses altered or missing source-manifest bytes, forged log hashes, modified
decisions and inconsistent result summaries.

Exit 0: every registered case passed its oracle on every variant. Exit 1:
some case or variant failed/was blocked. Exit 2: invalid manifest,
output-directory problem, or runner setup failure.

A full pass verifies **only the registered decisions with the given oracle**.
The runner does not infer a semantic oracle, prove soundness, validate tool
model assumptions, measure avoided human maintenance work, or certify an
upstream Rust compatibility guarantee.

## Scope of this initial deliverable

- Fully local Python 3.11+ CLI with strict versioned manifest and consumer
  contract; no hosted server, database, or external service.
- Compiler version fingerprint and optional exact SHA pin, build and test
  execution under selected `RUSTUP_TOOLCHAIN` values.
- Bounded child execution with process-group termination on POSIX, original
  disk-backed output retention, compiler identity checks and declared-input
  SHA-256 provenance, including explicit source-drift rejection.
- One named decision case is independently asserted against the same expected
  result across selected toolchains. Decision value types are compared as
  canonical JSON, so `true` is never mistaken for `1`. Floats are
  intentionally unsupported to avoid unwarranted numerical equality claims.
- The smoke example validates the mechanism, **not independent downstream
  adoption**. The next research milestone is integration against a real
  existing analysis with a separately justified semantic oracle.

For research history see [the project status](../docs/STATUS.md) and
[roadmap](../docs/ROADMAP_2027.md). The original P0–P9 evidence is unchanged.


## Validated native tool integrations — P10

Two real Rust tool integrations reuse the same v1 task-relative manifest and
independent verifier, while retaining their native diagnostics:

- [Clippy reusable adapter](../integrations/clippy/README.md): accepts a Cargo
  manifest path and a selected Clippy lint code, executes actual Clippy across
  both pinned compilers, deduplicates compiler-target repetitions by original
  package and source location, and demonstrates a real mutated-source semantic
  regression. Final [CI 50526592571](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50526592571)
  passed.
- [Stock Kani+CBMC adapter](../integrations/kani/README.md): builds exact
  upstream Kani source and verifies its existing proof harnesses, with six
  successful and one deliberately refuted proof per compiler pin. Final
  [CI 50525964334](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50525964334)
  passed.

These are *reference adapters in this repository*. A Python package install
alone installs the core kit, not the integration fixtures or pinned Kani
source. The Clippy adapter has a generic manifest+lint invocation; Kani's
heavy example has a predefined pinned upstream harness corpus. Neither tool
project has independently adopted this kit. See [P10 acceptance](../docs/COMPATIBILITY_KIT_P10_CONSUMERS.md).


**Native-tool verification:** To independently inspect actual Clippy or Kani
messages embedded in a completed native pilot bundle, run the second auditor
from this repository's root:

    python3 integrations/native_audit.py clippy OUT_CLIPPY
    python3 integrations/native_audit.py kani OUT_KANI

These commands supplement the core package's independently implemented
report/log consistency check. They accept only the two registered P10 native
tool formats and verify the source-case results; they are not general-purpose
third-party tool plugins installed with the core Python wheel.

## Diagnose a Clippy upgrade against a supported Rust version

Use a **trusted standalone crate** with a Cargo.lock and no existing
rust-version. Install the exact Rust releases with rustup and include Clippy
on the two comparison releases. Cache dependencies with cargo fetch --locked.
For example, from a parent directory after installing the CLI:

```bash
rust-semantic-compat diagnose crate/Cargo.toml \
  --floor 1.86.0 --before 1.89.0 --after 1.90.0 --out diagnosis
```

Choose the minimum version from your support policy. The command tests one
candidate for that policy. It never searches for the oldest working compiler.
Use a new output directory outside the package. Source copies omit top-level
target and .git. Cargo runs offline and locked with default features on the
host. Builds and tests execute code with your permissions. Use an isolated
environment for sensitive sources. Review logs and filenames before sharing.

| Exit | Interpretation |
|---|---|
| 0 | A candidate passed. Inspect diagnosis.txt and candidate.patch. |
| 1 | No patch. Check the behavior verdict even if the edit compiled. |
| 2 | Unsupported layout, ambiguous evidence or incomplete checks. Inspect stderr and the retained logs. |

One automatic suggestion may coordinate ordered, disjoint edits in one
file. Same-line insertions and extensions need a preceding replacement of
the entire primary span. The proposed patch changes Cargo.toml only.

Read the behavior field in diagnosis.json separately from the patch decision.
The suggested source runs through matched tests on the newer release.
Even a validated manifest patch may accompany a failing source suggestion.
Keep the original source in that case.

A clean before run, a failing after run, a successful suggested edit on the newer
Clippy and a compiler error at that edit on the minimum version are all
necessary. The tool then tests a manifest-only change against both Clippy
releases and runs cargo test --all-targets on the minimum and newer release.
Apply a reviewed patch from the crate root with git apply after checking it:

```bash
git apply --check ../diagnosis/candidate.patch
```

Diagnosis uses its own diagnosis.json and original command streams. The
existing verify command accepts check reports only. A passing command covers
the configured host and targets. Cargo test also succeeds for crates with
zero tests. Keep normal CI for dependencies, features, documentation and
other platforms. See [P13 scope and results](../docs/P13.md).

## Test an automatic edit

Install Clippy for the chosen release. Use a trusted standalone package
with Cargo.lock, cached dependencies and a fresh output path outside it.

```bash
rustup toolchain install 1.90.0 --profile minimal -c clippy
rust-semantic-compat check-fix crate/Cargo.toml \
  --toolchain 1.90.0 --lint clippy::manual_dangling_ptr --out comparison
```

The command runs Cargo Clippy --fix in a temporary copy. It checks the
changed bytes against one machine-applicable suggestion at one site.
It runs cargo test --locked --offline --all-targets on original, edited,
edited and original source. Each run uses a fresh target directory and
one test thread. Tests execute with your permissions. External state,
build scripts and compiler overrides are your responsibility.

Inspect behavior.json, logs and edited.rs when available. Exit 0 means
the same named tests passed on both versions. Exit 1 identifies repeatable
failures introduced by the edit. Exit 2 covers no executed tests, missing
or ambiguous edits, changed test names, failed baselines, inconsistent
repeats and unsupported output. Use standard libtest output with unique
test names across targets. Ignored tests and doctests provide no coverage.
Write assertions for the intended behavior. See [P16](../docs/P16.md).

## Review existing Cargo diagnostics

Use a complete Cargo Clippy --message-format=json stdout stream. The
review command runs offline. It produces review.json and a Rust driver
per flagged site in a new directory. It never evaluates source from
the diagnostic. The following example reuses P17 evidence.

```bash
python3 -m zipfile -e evidence/p17/repeat-downstream-0-17444600177.zip /tmp/p18-input
python3 -m compatkit review-edits /tmp/p18-input/diagnosis-1.90.0.out --out /tmp/p18-review
```

Exit 1 requests review. Exit 2 indicates a failed build, unsupported
suggestion in scope or invalid input. Exit 0 means no flagged sites in
scope. Always inspect unmodeled lints. Coverage is limited to direct,
single-line, single-replacement MachineApplicable suggestions for
manual_is_multiple_of, manual_div_ceil, clone_on_copy and
manual_dangling_ptr. A literal control only addresses zero division.
The command makes no minimum-Rust-version or global safety determination.

### Run a driver

Provide the same trusted adapter on both revisions. It defines
`fn sample(x: u64, y: u64) -> i128` and includes the generated driver
at file scope. For instance, for a project exposing a Boolean predicate,
the adapter calls the actual predicate and converts its result to i128.
For the archived DataProf example the two project expressions are shown
below as a standalone demonstration. The id selects the one flagged site.

```bash
set -eu
d=/tmp/p18-review
site=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["findings"][0]["id"])' "$d/review.json")
echo 'fn sample(x:u64,y:u64)->i128 { (x % y == 0) as i128 }' > "$d/a.rs"
echo 'fn sample(x:u64,y:u64)->i128 { x.is_multiple_of(y) as i128 }' > "$d/b.rs"
for side in a b; do
  cat "$d/$site.rs" >> "$d/$side.rs"
  rustc +1.90.0 --edition=2021 -C overflow-checks=yes "$d/$side.rs" -o "$d/$side"
done
"$d/a" > "$d/a1"
"$d/b" > "$d/b1"
"$d/b" > "$d/b2"
"$d/a" > "$d/a2"
python3 -m compatkit compare-edits "$d/review.json" "$site" "$d/a1" "$d/b1" "$d/b2" "$d/a2"
```

Expect exit 1 and two changed inputs. For full, previously recorded
DataProf observations run `python3 integrations/p18/reuse.py` from the
repository root. That path needs no Rust installation.

The adapter should use the project's type width, preserve control flow
and report a relevant scalar. Use x for the numerator or repetition count
and y for a variable divisor. Use the actual divisor for fixed arithmetic.
For cloning, return an observed effect such as a counter. For resource IDs
return the numeric value and never dereference the pointer. Reject inputs
outside the contract or document exploratory inputs separately.

Comparison requires four successful invocations and clean driver stdout.
Use identical compiler settings and unwinding panics. The comparison
checks site IDs, ordered inputs and repeated values. Exit 0 means sampled
agreement, 1 means a difference and 2 means incomplete evidence or a
failed underlying build. The caller owns source binding, toolchain
identity, successful process exits and input validity. A site ID cannot
authenticate an adapter or its output. See [P18 results](../docs/P18.md).

## Generate a native unit test

Use bind-tests for a free function defined in one Rust module. The
command reads the source, checks for one matching declaration and
writes a new file. It leaves the source untouched. Work in a disposable
checkout. For a module containing fn is_leap_year(year: i32) -> bool,
a minimal contract looks like this.

```json
{"function":"is_leap_year","cases":[[[1900],false],[[2000],true],[[2024],true]]}
```

Save it as leap.json outside the package. From that directory, with
a checkout in crate, run the following in a fresh temporary copy.

```bash
set -eu
rust-semantic-compat bind-tests crate/src/util.rs leap.json --out leap-test.rs
cat leap-test.rs >> crate/src/util.rs
(cd crate && cargo test --lib compatkit_contract -- --nocapture)
```

Check that exactly one named test ran. A successful Cargo exit with
zero matching tests provides no evidence. Repeat on the other revision
with the same inputs and compiler settings. The command accepts JSON
integers and Booleans, null for None, {"some":3} for Some(3) and
{"f64":3.01} for explicit finite binary64 values. Float assertions use
Rust equality. They do not compare bit patterns or allow a tolerance.
An expected string "panic" checks for any unwinding panic and cannot
establish its cause. Run only trusted projects.

The declaration check is textual. Comments, macros, nested modules,
conditional compilation, methods and generic inference can require a
manual test. Cargo checks actual name resolution and types. Use the full
suite separately. [P19](../docs/P19.md) documents the historical replays.

### Local review rules

review-edits also recognizes a narrow set of same-line forms in Clippy's
suggestion text and prefix. These include literal positive divisors in
parentheses, a local positive unsigned const, an immediately guarded
primitive divisor and a simple clone of an explicitly typed unsigned
literal. Controls stay in review.json. The rules assume ordinary primitive
semantics. They establish neither full control-flow facts nor correctness
outside the modeled risk. Keep native diagnostics and boundary tests.

## Check a registered method call

Install the CLI as above. Save this trusted example as `probe.rs` with
LF line endings and a final newline.

```rust
trait Check { fn is_multiple_of(self, y:u32)->bool; }
impl Check for u32 {
    fn is_multiple_of(self, y:u32)->bool { eprintln!("TRAIT"); self % y != 0 }
}
fn observe(x:u32)->bool { x.is_multiple_of(2) }
fn main() { println!("{}", observe(4)); }
```

```bash
rustup toolchain install 1.86.0 --profile minimal
rustup toolchain install 1.87.0 --profile minimal
rust-semantic-compat resolve probe.rs --before 1.86.0 --after 1.87.0 \
  --trait Check --expect false --out review
```

Use a new output directory. This example intentionally exits 1. Inspect
`review/resolution.json` and `review/candidate.patch`. The latter changes
one call to `Check::is_multiple_of(x, 2)`. Nothing edits your source.
Exit 0 means stable on the supplied observation, 1 means a detected
difference or a repaired compilation failure, and 2 means incomplete
evidence or an unsupported case. Check status and patch presence separately.

Only run trusted standalone Rust 2021 programs. Both versions execute
locally with your privileges. Register one single-line top-level
`fn observe` like the example, with an identifier receiver and simple
identifier or integer arguments. Supply the original trait as printed
in MIR and expected single-line stdout. No Cargo dependencies or modules
in separate files. The check depends on experimental textual MIR and
does not establish general equivalence. See [P20](../docs/P20.md) for
the separate Cargo pilot, controls, and observed limits.

## Plan repository qualifications

For a trusted Cargo library in a disposable checkout, install the optional
syntax parser. Capture the old build's Cargo JSON stdout and the library
MIR from each successful build. Keep the checkout, features, lockfile,
working directory and target platform fixed. Use clean, separate target
directories. Do not select a dependency MIR file.

```bash
python3 -m pip install -r integrations/p21/requirements.txt
cargo +1.88.0 rustc --locked --lib --target-dir /tmp/before \
  --message-format=json -- --emit=mir > before.jsonl
cargo +1.89.0 rustc --locked --lib --target-dir /tmp/after \
  --message-format=json -- --emit=mir > after.jsonl
```

Set `OLD_MIR` and `NEW_MIR` to the corresponding library files under
each target's `debug/deps`. Run from the workspace root with the kit installed.

```bash
python3 -m compatkit.repository --root . --method unlock --policy preserve \
  --messages before.jsonl --before "$OLD_MIR" --after "$NEW_MIR" --out plan
```

Use a new directory. Review `plan/plan.json`. Exit 2 indicates a review
case. Exit 0 means the planner reached a decision, which may be to validate
a migration. Only `preserve` requests candidates. The default `review`
and explicit `migrate` leave the source alone. If a repeatable compiler
error prevents new MIR, replace `--after "$NEW_MIR"` with `--build-failed`.
Never use this for missing files, installation failures or timeouts.

This offline command trusts supplied evidence. Verify it came from the
exact source you are editing. It does not authenticate logs or apply
patches. Test each candidate in a fresh tree. Require both builds, compare
the selected callees, rerun behavioral tests and inspect side effects,
unused imports and lint results. A successful build alone is insufficient.
See [P21](../docs/P21.md) for known misses and the experimental replay.

## Inspect a compiler-selected call directly

This research adapter requires a pinned nightly with private compiler
libraries on x86-64 Linux. Run only on trusted code. From the repository
root with Python 3.11+ and rustup, use a fresh working directory.

```bash
set -eu
out=$(mktemp -d)
echo "$out"
for date in 2025-05-01 2025-07-15; do
  pin=nightly-$date
  rustup toolchain install "$pin" --profile minimal -c rustc-dev -c llvm-tools-preview
  root=$(rustc +"$pin" --print sysroot)
  rustc +"$pin" --edition=2021 integrations/p22/observer.rs -L "$root/lib" -o "$out/$date"
  LD_LIBRARY_PATH="$root/lib" P22_OUTPUT="$out/$date.tsv" \
    "$out/$date" --sysroot "$root" --edition=2021 --crate-type lib \
    --emit=metadata -o "$out/$date.rmeta" integrations/p22/development.rs
done
rc=0
python3 -m compatkit.direct --before "$out/2025-05-01.tsv" \
  --after "$out/2025-07-15.tsv" --method choose --root . --out "$out/report" || rc=$?
test "$rc" = 2
cat "$out/report/report.json"
```

The comparison deliberately exits 2 because generic and virtual calls
lack a concrete static selection. Inspect `$out/report/report.json`.
Exit 1 reports a target difference. Exit 0 means matching observed
targets under this projection. Indeterminate evidence takes priority.
Neither an equal body nor matching output establishes semantic equivalence.
The compiler driver may leave partial files on failure. Supply only
successful observations of the same source, features and target. Record
compiler identities and source hashes separately. Builds execute project
code and dependencies. Treat evidence as private.

The default policy requests review. For tentative qualifications install
`integrations/p21/requirements.txt` and supply `--policy preserve`. The
command only writes review diffs. A trait qualification cannot reliably
restore a different receiver type. Validate in a fresh checkout with both
compilers, selected targets and explicit behavior. For Cargo see the
[disposable wrapper](../integrations/p22/repositories.py) and
[assessment](../docs/P22.md). The optional context experiment has a
separate output schema and does not feed this command.


## Compare instantiated calls

From the repository root, using Python 3.11+ with a fresh temporary directory,
replay trusted [P23](../docs/P23.md) captures without installing rustc.

```bash
python3 integrations/p23/audit.py
work=$(mktemp -d)
for date in 03-01 04-01 05-01 06-01 07-15; do
  python3 -m zipfile -e "evidence/p23/mono-nightly-2025-$date.zip" "$work/$date"
done
python3 -m compatkit.identity "$work"/*/fixed
```

Supply directories in chronological order. Each must contain case.rs,
capture.json and calls.tsv. Read every adjacent edge. A valid comparison
returns 0 for matches only, 1 for known changes and 2 when any edge is
unknown, including this example. Require valid JSON output before reading a
status as a comparison. Invalid inputs can also exit nonzero. The CLI
checks source and observation hashes. Confirm provenance and configuration
separately. A match does not certify behavior.

For fresh capture in a trusted, disposable Linux checkout with rustup,
Python and GNU nm, run the following once with no results directory.

```bash
python3 integrations/p23/history.py nightly-2025-05-01
python3 -m compatkit.identity results/fixed results/changed
```

This installs private compiler components and runs the fixture. The second
comparison intentionally changes a cfg flag on one compiler. See the report
for scope and the separate five-compiler experiment.


## Discover external call changes

Run from the project root on Python 3.11+. The [P24 report](../docs/P24.md)
defines the supported compiler pins, family comparison and limitations.
This command requires no method list or target oracle.

```bash
python3 integrations/p24/audit.py
work=$(mktemp -d)
for z in evidence/p24/control-*.zip; do
  python3 -m zipfile -e "$z" "$work"
done
python3 -m compatkit.discover "$work"/*/v1-original.tsv --fixed-source \
  --tests "$work"/nightly-2025-05-01/v1-original-roots.out
```

Look for target_change, then inspect candidate_tests. The latter is a
partial reverse call graph intersected with a flat native libtest listing.
The CLI reports JSON and returns zero on successful analysis, even with
changes. It does not certify compatibility. Omit --fixed-source for edited
trees. Use it only after confirming identical sources and file coordinates.

For the dependency revision and edit experiment, run the following.

```bash
python3 -m zipfile -e evidence/p24/registry-releases.zip "$work"
p="$work/nightly-2025-05-01"
python3 -m compatkit.discover "$p/old-plain.tsv" "$p/new-edited.tsv" \
  --locks "$p/old.lock" "$p/new.lock"
```

Lockfiles enable package review under conventional crate naming. Unpaired,
ambiguous and unsupported sites need separate inspection. To collect fresh
data run python3 integrations/p24/replay.py hld or substitute dotslash
in a fresh disposable Ubuntu 24.04 checkout with rustup and network access.
This downloads, builds and executes third-party Rust code. Use trusted
revisions only. Verify commands.json exits and both captures before comparing.


## Check a Kani model obligation

P25 supplies a repository-local gate for a single stock Kani harness
with regular output. Add a unique kani::cover!(true, "P25 divisor reached")
inside the model body when the policy requires at least one reachable
invocation. A caller may require several distinct labels. Preserve both
streams of the completed command and its actual exit code. The policy
must be registered independently of the current output.

Replay the two recorded versions using Python 3.11+ at the project root.

```bash
python3 integrations/p25/audit.py
work=$(mktemp -d)
for v in 0.58.0 0.65.0; do
  python3 -m zipfile -e "evidence/p25/contract-$v.zip" "$work/$v"
  p="$work/$v/coverage"
  python3 integrations/p25/check.py weak "$p/weak.out" "$p/weak.err" \
    --exit-code 0 --require "P25 divisor reached"
done
```

The recorded exit codes for both weak harnesses are zero. The first
gate accepts. The second returns 1 for a missing required cover while
the original proof remains successful. The gate returns 2 for invalid
inputs or unsupported evidence it detects. Any nonzero gate exit blocks
acceptance. The parser targets P25 regular-format logs with one harness
and a final completion line. It assumes trusted, complete evidence.
Use a tracked expected label, check the exact harness, and acknowledge
deliberate changes to the specification during review.

A second option generates a disposable sensitivity probe for the simple
one-line, free-function stub syntax in the example.

```bash
python3 -m compatkit.modelprobe integrations/p25/case.rs weak "$work/probe.rs"
```

Run the original and the probe separately with the same Kani release
and flags. In the archived setup the invocation for the probe is

```bash
kani "$work/probe.rs" -Z stubbing -Z function-contracts --harness weak --exact --output-format=regular
```

An explicit P25_entered_model counterexample is evidence of reach.
A compiler failure is inconclusive. A passing probe calls for review.
This generator is a narrow text transformation on trusted fixtures.
Inspect its diff. It is not a Rust parser and cannot establish that the
replacement is faithful. Keep an unmodified production check as well.

[Study, limitations and measurements](../docs/P25.md)


## Inspect Kani model reach

The [P26 research integration](../docs/P26.md) reads one Kani 0.68.0
regular-output proof, its actual exit code, the corresponding metadata and
a source inventory. From the repository root, try the archived Cobalt example.

~~~sh
d=$(mktemp -d)
python3 -m zipfile -e evidence/p26/real-browser.zip "$d"
python3 integrations/p26/readproof.py --harness populated_back_keeps_cursor_in_range \
  --log "$d/0-zero.out" --exit-code 0 --inventory "$d/inventory.json" \
  --metadata "$d/0-original-0.json"
~~~

The example uses the unmodified harness metadata to check the instrumented
run's binding list. For your own logs supply matching metadata, the actual
exit status and either an inventory or --source with the unmodified harness
file and integrations/p21/requirements.txt installed. Use unique short names.
Trust the provenance of these inputs separately. The command checks consistency
of the binding names. It cannot authenticate which build produced them.

Exit zero means the reader recovered a verified harness. Inspect each edge
separately. An unobserved model has no matching probe. A satisfied cover
only witnesses at least one path. Exit one means unresolved or incomplete
verification and two means input or binding error. This research reader is
not installed with the v0.1 package.
