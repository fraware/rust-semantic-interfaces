# Historical Rust compiler decisions

[25-report register](REGISTER.md) · [Clippy matrix](CLIPPY.md) · [Edit validation](#validate-a-suggested-edit) · [Project study](#five-project-comparison)

[Resource lifetime](RESOURCES.md) · [Downstream replay](DOWNSTREAM.md) · [Review timing](STUDY.md#local-timing-pilot) · [Runner comparison](RECONCILE.md)

Run `python3 benchmark/history.py --install > observations.jsonl` on x86-64 GNU/Linux
with rustup. Omit `--install` when the six minimal release toolchains are already
installed. The runner compiles each embedded witness as an edition 2021 library,
emits metadata and records the release, commit, source digest, acceptance and
diagnostics. CI checks the complete matrix against [baseline.json](baseline.json).

| Upstream | Independently specified question | Before | Affected sample | Later sample |
| --- | --- | --- | --- | --- |
| [137128](https://github.com/rust-lang/rust/issues/137128) | Does a raw identifier work as a constant name? | 1.68 accepts | 1.69 rejects | 1.91 accepts |
| [115423](https://github.com/rust-lang/rust/issues/115423) | Does formatting reject 300 with a u8 suffix, beyond the maximum 255? | 1.70 rejects | 1.71.1 accepts | 1.81 rejects |
| [114730](https://github.com/rust-lang/rust/issues/114730) | Is an unused associated constant on a private type reported? | 1.70 warns | 1.71.1 silent | 1.81 warns |
| [112895](https://github.com/rust-lang/rust/issues/112895) | Does tuple equality satisfy the registered cross-lifetime bound? | 1.69 accepts | 1.70 rejects | 1.91 still rejects |
| [112856](https://github.com/rust-lang/rust/issues/112856) | Does a diverging expression coerce inside the tuple? | 1.68 rejects | 1.70 rejects | 1.91 rejects |

Three witnesses exhibit a change and recovery, one a persistent change and one
no transition in this sample. Only the first three count toward the 25-case
recovery target. Sampled endpoints do not establish the first affected or fixed release.
[116631](https://github.com/rust-lang/rust/issues/116631) duplicates the formatting
case. [126562](https://github.com/rust-lang/rust/issues/126562) describes a deliberate
promotion change. Neither counts as another regression.

These are original small probes distributed with the kit under MIT. The links document
the reports that motivated them. No upstream repository checkout is needed.
The [discovery run](https://github.com/fraware/rust-semantic-interfaces/actions/runs/52415556788)
supplied the frozen observations. Matching them tests historical reproducibility,
including reproduction of incorrect behavior. This is a retrospective sample selected
for small standalone examples. It estimates neither detection rates nor general
compiler correctness. Keep prospective evaluations disjoint from these cases.

## Clippy and a necessary clone

[Upstream 10870](https://github.com/rust-lang/rust-clippy/issues/10870)
reported a false positive in conditional cloning. This fourth recovered case
uses a separate Cargo consumer and an edit control. Run from the repository root.

```bash
for version in 1.69.0 1.70.0 1.91.0; do
  rustup toolchain install "$version" --profile minimal --component clippy
done
python3 benchmark/consumer.py
```

The runner creates a locked package and checks both adjacent pairs. It verifies
both evidence directories before comparing observations against the
[initial run](https://github.com/fraware/rust-semantic-interfaces/actions/runs/52416147517).
Cargo accepts the original in all three releases. Only 1.70 flags the clone.
Removing it moves the label, and the later read fails with E0382 in every release.
The repeated 1.70 observation is a consistency check, counted once.
The test checks the effect of deleting the clone directly. It does not evaluate
automatic application of every Clippy suggestion.

## Localize a compiler disagreement

Run `python3 benchmark/localize.py --install` to investigate
[115423](https://github.com/rust-lang/rust/issues/115423). The default experiment
adds two unrelated lines to the small witness as a reduction control. The runner
bisects the nightly interval, then evaluates every date to reject reversals.
It tries deleting chunks of lines and finally each single line. Both sides must
retain the specified acceptance and error-code contrast. A missing nightly,
unexpected diagnostic or unsuccessful compiler probe interrupts the search.

For another trusted single-file 2021 library supply `--source input.rs`,
`--start YYYY-MM-DD`, `--end YYYY-MM-DD`, `--diagnostic E0308` and
`--direction new-error` or `lost-error`. Use 2–14 consecutive dates.
The result identifies the earliest affected nightly in that interval.
A nightly contains multiple commits. Establishing causality at the individual
commit level needs additional builds. A line-minimal output might retain a
different occurrence of the same error. Inspect its source before attribution.

## Validate a suggested edit

Install Clippy for 1.81.0 and run `python3 benchmark/edits.py`. For another
trusted locked single-package crate run the following from the kit checkout.

```bash
python3 -m compatkit check-fix /path/to/Cargo.toml --toolchain 1.81.0 \
  --lint clippy::needless_return --out /tmp/new-edit-study
```

The checker needs one machine-applicable edit at one site. It compares Cargo's
actual fix against the recorded replacement, checks both source trees, then
runs tests in original, edited, edited, original order. Read `behavior.json`
and inspect `edited.rs` locally. Only share reviewed evidence. An absent fix,
ambiguous test inventory or missing tests is inconclusive. The positive control
removes a redundant return. The second control removes an observable custom
clone operation on a Copy type. This deliberately unusual implementation
illustrates the limit of a compilation check.

## Five-project comparison

The [locked consumer](projects/Cargo.lock) exercises the released interfaces of
[autocfg](https://crates.io/crates/autocfg/1.4.0),
[version_check](https://crates.io/crates/version_check/0.9.5),
[rustversion](https://crates.io/crates/rustversion/1.0.22),
[rustc_version](https://crates.io/crates/rustc_version/0.4.1) and
[rustc_version_runtime](https://crates.io/crates/rustc_version_runtime/0.3.0).
They all answer whether the compiler is at least 1.81.0. The expected decision
comes from the numeric release registered before each run. These are five APIs
in one consumer with shared dependencies, including a direct dependency of
rustc_version_runtime on rustc_version. They are correlated observations.

```bash
for v in 1.79.0 1.80.0 1.81.0 1.82.0; do
  rustup toolchain install "$v" --profile minimal --component clippy
done
python3 benchmark/projects.py --out /tmp/new-version-study
python3 -m compatkit verify /tmp/new-version-study/report
python3 benchmark/discover.py
```

The study fetches pinned crates first, then builds offline. For each compiler
it measures the original interface outputs and two injected controls. One
inverts only the first output. The other inverts all five. Both leave the
upstream crates unchanged. Counts below use one trial per compiler and condition.

| Condition | Cargo check failures | Clippy warning runs | Agreement test failures | Independent expectation failures |
| --- | ---: | ---: | ---: | ---: |
| Original | 0/4 | 0/4 | 0/4 | 0/4 |
| One inverted | 0/4 | 0/4 | 4/4 | 4/4 |
| All inverted | 0/4 | 0/4 | 0/4 | 4/4 |

The independent check detects four additional injected cases over the union of
these baselines. Its extra information is the version expectation. A conventional
unit test with that same expectation would detect the same injected mistakes.
No upstream defect or population-level detection rate follows from this experiment.
The three-case report intentionally fails compatibility and passes evidence replay.

## Finite observation contracts

Run `python3 -m compatkit discover rows.json`. Supply 2–512 JSON rows sharing
1–14 observation keys. Keep labels independent of candidate inputs in empirical work.

```json
[
  {"observations":{"a":false,"b":false},"decision":false},
  {"observations":{"a":true,"b":false},"decision":true},
  {"observations":{"a":true,"b":true},"decision":true}
]
```

Every pair with different decisions must differ on some retained observation.
The algorithm enumerates subsets, excludes those missing a distinguishing pair
and returns all minimum-cardinality survivors. Each omitted-key witness contains
two zero-based row indices that collide after deleting that key. Identical full
observations with different decisions produce an explicit collision and exit 1.

The synthetic study in `discover.py` asks whether any of five mismatch flags
is set. On the three registered control patterns one flag suffices. That shortcut
misses 15 of the other 29 patterns. Exhaustive evaluation of all 32 patterns
needs all five flags. This establishes finite sufficiency for that truth table
alone. It does not establish a general theorem about Rust programs.

## Expanded Clippy screen

The [40-report matrix](CLIPPY.md) separates unavailable lints, rejected probes,
warnings and quiet observations. Only six new reports have both a quiet earlier
release and a later recovery around the warning. Together with the original four
cases this yields ten observed onset-and-recovery sequences. The second cohort
adds fifteen more. See the [register](REGISTER.md) for scope and exclusions.

On Linux with Python 3.11+, rustup, network access and room for multiple toolchains,
replay the second cohort from the repository root. CI splits these groups across
fresh runners. The commands install compilers, documentation and a Wasm target.

```bash
set -e
for group in types analysis docs targets; do
  python3 benchmark/reproduce.py "$group" --install
done
```

See the [downstream and Clippy study](STUDY.md) for paired results,
[contract refinement](REFINEMENT.md) for proof scope and
[the prospective protocol](PROSPECTIVE.md) for the frozen evaluation.

For the numeric formatting example, [nightly replay](nightlies.json) locates the
first affected nightly in the tested interval on 2023-04-22. The preceding
nightly rejected the out-of-range literal. The reducer retained the single
formatting line after removing both control lines.
