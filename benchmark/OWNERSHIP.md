# A Clippy edit that changes who owns the last item

A loop adds up the values in reference-counted handles. It also tries to
recover the inner value when it holds the only strong reference. A test of
the sum passes before and after the edit. The ownership decision changes.

## Small example

Create an empty binary package and put this in `src/main.rs`.

```rust
use std::rc::Rc;

fn main() {
    let mut total = 0;
    let mut recovered = 0;
    for item in std::iter::repeat(Rc::new(7)).take(1) {
        total += *item;
        if Rc::try_unwrap(item).is_ok() {
            recovered += 1;
        }
    }
    println!("{total} {recovered}");
}
```

With the original expression the iterator holds a strong reference and
yields a clone. With `std::iter::repeat_n(Rc::new(7), 1)` the iterator
moves out its only item. The value printed first stays 7. The second number
changes from 0 to 1. Keeping another strong handle alive until after the
loop prevents successful unwrapping in both programs.

The standard library documents [reuse of the original item](https://doc.rust-lang.org/std/iter/fn.repeat_n.html)
and the uniqueness condition for [Rc](https://doc.rust-lang.org/std/rc/struct.Rc.html#method.try_unwrap)
and [Arc](https://doc.rust-lang.org/std/sync/struct.Arc.html#method.try_unwrap).
The issue here is whether automated rewriting preserves an ownership-sensitive
client's behavior. Where that matters, retain the original iterator and add a
test of the ownership decision. Scope any lint allowance to the relevant code.

## Discovery and checks

We selected eight small examples to stress the distinction between ordinary
return values and additional observations. [Initial run](https://github.com/fraware/rust-semantic-interfaces/actions/runs/52627376380)
used default Clippy on Rust 1.85.0, 1.91.0 and 1.101.0. Of 24 lint-release
pairs, 17 had one eligible edit group, eight changed an additional observation,
and nine preserved both observations. Seven lacked an eligible edit.
All 17 passed the value test after the edit. The script applies lower-confidence
suggestions only as experiments. The eight changes cover three mechanisms.

| Lint | Recorded change | Releases with this change |
| --- | --- | --- |
| unnecessary_fold | Iterator visits fall from four to two | All three |
| manual_clamp | The NaN input yields NaN after the edit instead of a bound | All three |
| manual_repeat_n | Clone calls fall from three to two | 1.91 and 1.101 |

The first mechanism has a [prior report](https://github.com/rust-lang/rust-clippy/issues/3351).
The third motivated the [ownership follow-up](https://github.com/fraware/rust-semantic-interfaces/actions/runs/52627723468).
This follow-up uses standard types without custom Clone implementations.
The design is exploratory. The examples share implementation mechanisms and
were selected to expose behavior changes. Counts provide no prevalence estimate.

[ownership.py](ownership.py) applies the exact default diagnostic spans in
temporary packages. All eight positive cases (two handle types, counts 1 and
3, two releases with a suggestion) changed from zero successful unwraps to
one. All four zero-count cases stayed at zero. On 1.85 none of these six
examples received a suggestion. The experiment checks the original, edit,
edit and original in order. It reuses Cargo build caches within each case.

## Formal scope

[Ownership.lean](Ownership.lean) models a single sequential iterator with a
fixed number of external strong owners. The loop releases each failed unwrap
before advancing. The iterator retains an owner on every clone step and none
when moving its final item. Unwrapping succeeds exactly at strong count one.
By induction, cloning every item yields zero successes. Moving the final item
yields one precisely for a nonempty iteration with zero external owners.
Lean verifies this for all natural counts. The model assumes these transition
rules. It does not derive them from compiler internals, concurrent behavior,
allocation semantics or arbitrary consumers.

## Prior evidence

On 29 December 2026 we checked the [lint request](https://github.com/rust-lang/rust-clippy/issues/13271),
[introducing PR](https://github.com/rust-lang/rust-clippy/pull/13858),
[review discussion](https://github.com/rust-lang/rust-clippy/pull/13858#discussion_r1901447630)
and [1.101 lint implementation](https://github.com/rust-lang/rust/blob/4fe83d837d4fb63f0c49e9bf5c74ea07cb8ced25/src/tools/clippy/clippy_lints/src/methods/manual_repeat_n.rs).
The clone optimization was already known. Searches for manual_repeat_n,
repeat_n, try_unwrap and related terms did not identify this particular
ownership example in the results reviewed. Priority and upstream acceptance
remain open. This is a constructed client, separate from the frozen studies.

## Does Cargo actually apply it?

[Native replay](https://github.com/fraware/rust-semantic-interfaces/actions/runs/52628063083)
uses Cargo's own `clippy --fix` with default lint levels in a fresh package
for each row of the design. It checks the source delta byte for byte and
compares debug and release builds before and after the edit. The expression
uses count one. The two profiles agreed in every case.

| Release | Applied by Cargo | No external owner | One retained owner |
| --- | --- | --- | --- |
| 1.85.0 | 0/4 | 0 → 0 | 0 → 0 |
| 1.86.0 | 4/4 | 0 → 1 | 0 → 0 |
| 1.91.0 | 4/4 | 0 → 1 | 0 → 0 |
| 1.101.0 | 4/4 | 0 → 1 | 0 → 0 |

Both handle types gave the same counts. These releases bracket the change
between sampled stable builds. This is an edit-induced difference. No
compiler miscompilation or previously unknown downstream incident follows.

## Reproduce from the repository root

Use Python 3.11+, rustup, Cargo and an x86-64 Linux host. The scripts use
temporary dependency-free packages. Toolchain installation needs network
access. The optional proof check uses Lean 4.19.0.

```bash
set -e
for v in 1.85.0 1.86.0 1.91.0 1.101.0; do
  rustup toolchain install "$v" --profile minimal --component clippy
done
python3 benchmark/effects.py
python3 benchmark/ownership.py
python3 benchmark/native_fix.py
python3 benchmark/ownership_contract.py
lean benchmark/Ownership.lean
```

[Recorded measurements](effects-baseline.json) include compiler revisions,
suggestions where available, edited source digests and control outcomes.
The last Python command varies only the presence of the ownership assertion
and a retained handle on Rust 1.101.0. The kit checks a single selected lint
in isolated copies and repeats the tests with separate build directories.
A value-only test should pass throughout. The ownership assertion should
detect a regression only in the absence of the extra owner. An ordinary
Cargo test given the same assertion should catch the same change.
