# What does a compatibility contract preserve?

Suppose a migration records a vector of integer counts. Each observer returns a
linear combination of those counts, and the task needs one more linear combination.
Which observers determine the target on every integer input?

Run from the root with Python 3.11+ and Lean 4.19.0.

```bash
python3 -m compatkit refine benchmark/linear.json --lean Result.lean
lean Result.lean
lean benchmark/Contracts.lean
```

The example targets the first count from a total, a difference and an
unrelated count. The first two together determine the target because their
sum equals twice the first count. Either alone loses information. The
generated proof checks the universal implication on integers and three
specific collisions. The separate Lean theorem `exact_example` characterizes
all adequate subsets, including those containing the unrelated observer.

## Counterexamples and refinement

Each hypothesis selects some rows of an integer matrix A. Let d denote the
target row. Two inputs x and y invalidate that hypothesis when A(x−y) = 0
and d(x−y) ≠ 0, with A restricted to the selected rows. The implementation
uses exact rational elimination. There are two outcomes.

1. If d belongs to the rational row span, clearing denominators yields
   a positive scale s and integer weights w with s d = w A. Equal retained
   observations imply equal scaled decisions. Cancellation gives equal decisions.
2. Otherwise a nonzero residual selects a free coordinate. Back substitution
   and denominator clearing construct an integer direction v with A v = 0
   and d v ≠ 0. The pair (0,v) disproves the hypothesis.

Every adequate contract has to include an observer distinguishing that pair.
The next proposal skips all subsets missing any such constraint. The search
starts with the empty set, then visits increasing cardinalities in lexical
order. No skipped candidate is sufficient. The first success has minimum
cardinality. If no observer distinguishes the pair, no selection suffices.
Worst-case search is exponential in the number of observers. Inputs are
restricted to 1–14 nonempty observation names, 1–32 dimensions and integer
coefficients of magnitude at most one billion.

## Proof scope

`Contracts.lean` proves that sufficiency is equivalent to existence of a
decoder on retained observations and proves the distinguishing-pair rule
for arbitrary state types. It separately proves minimality for the example.
The generated Lean file contains the arithmetic statements for a concrete input.
Run Lean to check it. Python code generation, the elimination implementation,
the interpretation of measurements and the extraction of a Rust model remain
outside those proofs. CI independently checks certificates and all smaller
subsets on 250 deterministic randomized instances.

The domain is the full integer lattice. Reachability restrictions, machine
overflow, non-linear predicates and temporal ordering are absent. A separating
integer point need not be a realizable compiler execution. A smaller domain
might admit a smaller contract.
