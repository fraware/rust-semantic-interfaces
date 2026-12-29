# Which observations make an iterator rewrite safe?

The [original ownership example](OWNERSHIP.md) exposes a difference on the
last item. There is also a difference when there **is no item**. A zero-length
iterator can release its seed immediately. A resource can disappear even if
the caller never invokes `next`.

## What we measured

[resource.rs](resource.rs) keeps the iterator alive, consumes a prefix of
length k from n items, and releases each item before advancing. It varies
external owners and weak references independently. It measures value sums,
strong and weak counts, successful unwraps, exclusive borrows, and destructor
counts before and after dropping the iterator. Both expressions are written
explicitly. This separates iterator semantics from lint availability.

The grid contains 342 paired cases per build. We used Rc and Arc, lengths
0, 1, 2, 4 and 7, every prefix including zero, and zero to two external strong
and weak handles. Rust 1.86.0 and 1.101.0 at optimization levels 0 and 3
produced identical rows. Count each pair once.

| What changed? | Pairs | Condition in the sequential model |
| --- | ---: | --- |
| Destruction before iterator drop | 30 | k = n and no external strong owner |
| Successful ownership recovery | 24 | Same, with k positive |
| Successful mutable borrowing | 8 | Same as recovery, with no weak observer |
| Sum of yielded values | 0 | All inputs use the same integer payload |
| Destructor count after iterator drop | 0 | Both policies have released the seed |

These events overlap. The original seed survives until iterator destruction.
The replacement retains a seed only while items remain. Two owner types and
three weak counts account for the six extra destruction cases at n = 0.
The experiment is single-threaded, including Arc.

## A standard channel can disconnect earlier

[channel.py](channel.py) asks native Cargo Clippy to rewrite an iterator
of standard-library channel senders. It checks the exact source change,
sends and drains each message, then polls the receiver before and after
dropping the iterator. It uses no custom Clone or Drop implementations.

For lengths 0, 1, 2 and 5, every prefix and both choices of an extra sender,
four of 24 cases changed before iterator drop. With no spare sender at
exhaustion, the receiver reported Disconnected after the edit. The original
iterator kept the channel open and empty. All 24 message sequences and all
post-drop decisions agreed. Debug and release on Rust 1.86.0 and 1.101.0
gave identical results within each source version. This is a constructed
single-threaded case. See the [CI run](https://github.com/fraware/rust-semantic-interfaces/actions/runs/52630698605).

## Discovery and transfer

[resources.py](resources.py) labels each pair by the three Boolean changes
in destruction, recovery and borrowing. Seven supplied facts describe the
original context. They are presence of other strong owners, presence of weak
handles, exhaustion, empty input, zero steps, multiple input items and multiple
steps. Neither edited-output values nor decisions enter the features.

We fit on all 54 Rc rows of length 0, 1 or 2. The kit enumerates all minimum
separating subsets and supplies a collision for each omitted feature.
Both minimum joint contracts classified **117/117** Arc rows of lengths 4
and 7 with no missing patterns. The remaining 171 pairs contribute to the
model check only. This transfer uses related constructed inputs, with the
feature vocabulary designed around the mechanism. It is not a blind test
on new projects. [Recorded results](resource-baseline.json) include omission
indices into the Rc training rows in execution order.

## Exact result for the seven features

Write A for another strong owner, W for a weak observer, E for exhaustion,
Z for empty input and K for zero steps. Let S be any retained subset of the
seven facts. [Projection.lean](Projection.lean) verifies for all natural
prefix lengths, remaining lengths and alias counts that S determines the
joint outcome exactly when

```text
A ∈ S ∧ W ∈ S ∧ E ∈ S ∧ (Z ∈ S ∨ K ∈ S).
```

The two minimum contracts each have four features. When exhausted, zero
steps and empty input coincide. When not exhausted, the original and the
replacement still hold the seed, making that distinction irrelevant.
The lower bound follows from explicit pairs of feasible states. In particular
two consumed items with zero versus one remaining force the exhaustion bit
even if both multiplicity indicators are retained. The bound is relative
to the seven predefined facts. It is not an information bound on arbitrary
encodings of three outcomes.

## Adaptive clients

[Resource.lean](Resource.lean) separates three access classes. A shared item
allows neither operation. An owned item with weak observers permits recovery
only. A sole owner with no weak observers permits both. Any encoding supporting
both answers must distinguish all three classes. A single Boolean cannot.

The adaptive theorem permits a client to stop or choose its next action from
its previous observation. For every finite horizon, equality of both output
traces is equivalent to checking a local condition along the original
execution alone. The proof uses induction. Equal observations force the same
next state. At the first unequal observation, the traces differ regardless
of future behavior. Equality for every horizon follows by quantification.

For clients observing recovery and borrowing, the local criterion excludes
a release step without another strong owner. For borrowing alone a weak
observer also protects the result. For exact reference counts every release
is observable. These theorems assume a common deterministic step function,
fixed observation vocabulary and stated ownership transitions. They do not
prove that arbitrary Rust rewrites preserve behavior. Destructor timing
between items, concurrent scheduling, raw addresses and other side effects
need their own observations. Rust comparisons check the selected bridge
assumptions on the grid, outside the Lean proof.

## Reproduction

From the repository root with Python 3.11+, rustup, Linux and Lean 4.19.0, run the following commands.

```bash
set -e
for v in 1.86.0 1.101.0; do
  rustup toolchain install "$v" --profile minimal --component clippy
done
python3 benchmark/resources.py
python3 benchmark/channel.py
python3 -m unittest discover -s benchmark
lean benchmark/Resource.lean
lean benchmark/Projection.lean
```
