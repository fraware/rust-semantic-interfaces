# Historical Rust compiler decisions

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
