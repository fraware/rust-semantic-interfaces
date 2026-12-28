# Which task would justify a compiler change?

Private research brief · 19 December 2026 · Decision pending human review

**Keep the accessor frozen. Prioritize a question about trait lookup in Kani [#4252](https://github.com/model-checking/kani/issues/4252).** Its author identified duplicate logic and a compiler crash during development. The pinned Kani source still identifies the duplicate. Both Rust revisions expose a plausible route using existing operations. A successful migration here would let us measure an improvement with zero additional compiler API. The target is one lookup inside path resolution. The surrounding resolver and driver still depend on the compiler.

This is an assessment of public records for the project owner. Neither issue below constitutes a request for our patch, an agreed specification, or a commitment to review. Keep [the human record](HUMAN_REVIEW_GATE.md) blank until independent answers arrive.

## Two live use cases

### 1. Kani needs a lookup result it trusts

[@carolynzech’s issue #4252](https://github.com/model-checking/kani/issues/4252) proposes using more public operations for path resolution and attributes. The author reports an internal compiler error during development of [#4250](https://github.com/model-checking/kani/pull/4250). Reproduction of that historical crash is unconfirmed here.

At Kani [9bf41c8, lines 859–897](https://github.com/model-checking/kani/blob/9bf41c80c4f6aa222b437f0bcf80d15c632b2867/kani-compiler/src/kani_middle/resolve.rs#L859-L897), the explicit TODO names this issue. Two callers need separate treatment.

| Caller | What happens today | Dependency to test |
|---|---|---|
| [Path segment on a known trait](https://github.com/model-checking/kani/blob/9bf41c80c4f6aa222b437f0bcf80d15c632b2867/kani-compiler/src/kani_middle/resolve.rs#L154-L179) | Obtains internal associated item IDs and takes the first name match | Conversion of the input trait, ordered enumeration and returned item identity |
| [Unqualified search](https://github.com/model-checking/kani/blob/9bf41c80c4f6aa222b437f0bcf80d15c632b2867/kani-compiler/src/kani_middle/resolve.rs#L443-L466) | Iterates public trait definitions, converts each tested item back to an internal ID, then resolves implementations and checks uniqueness | Move only the inner lookup out of the compiler-dependent component. Count the remaining conversions for errors and implementation resolution. |

**The subtlety is name matching.** [The shared predicate](https://github.com/model-checking/kani/blob/9bf41c80c4f6aa222b437f0bcf80d15c632b2867/kani-compiler/src/kani_middle/resolve.rs#L945-L949) compares the last segment of a printed definition path. The stable helper still calls it. Renaming a caller or delegating to that helper alone leaves a privileged operation inside the loop.

The [public operation](https://github.com/rust-lang/rust/blob/137d1d49458b73b7b85d2c1599d8730886d65e47/compiler/rustc_public/src/ty/def.rs#L295-L303) returns ordered items in the inspected implementation. In [November](https://github.com/rust-lang/rust/blob/137d1d49458b73b7b85d2c1599d8730886d65e47/compiler/rustc_public_bridge/src/context/impls.rs#L781-L792) and [December](https://github.com/rust-lang/rust/blob/78147363537551730187a46a130ed2bc2b08a8bd/compiler/rustc_public_bridge/src/context/impls.rs#L781-L792), the bridge uses the same internal enumeration for ordinary traits and returns an empty list for trait aliases. The API eagerly materializes items. Order, handling of aliases and conversion costs need explicit review.

Two comparison arms already exist in principle. [Typed names](https://github.com/rust-lang/rust/blob/78147363537551730187a46a130ed2bc2b08a8bd/compiler/rustc_public/src/ty/tys.rs#L1361-L1388) distinguish functions, named constants, normal types, anonymous constants and synthetic associated types. [Public definition names](https://github.com/rust-lang/rust/blob/78147363537551730187a46a130ed2bc2b08a8bd/compiler/rustc_public_bridge/src/context/impls.rs#L276-L283) use different printer options from Kani's direct call. Neither route has established equivalence. A textual match alone risks concealing the wrong item.

**Proposed test, conditional on task confirmation.** Give a restricted crate a session-valid public trait handle and the requested spelling. Permit associated-item enumeration, item kind, ID and public name. Exclude source parsing, private imports and driver-supplied names of candidates, indices or answers. Compare each arm with both actual callers. Within the same session, check exact selected definition, kind, absence or ambiguity, error class and resulting stub or contract target. Require independently expected targets as well as current behavior. A disagreement with the reference is an investigation, never an automatic correction. Include local and foreign traits, generic methods, duplicate names across traits, type and value namespaces, missing items, raw identifiers, Unicode, aliases, unnamed items, and return-position impl Trait in traits. Check reachability of each case separately. Count driver conversions, visited items and forced queries. Retain unsupported and failed cases. A wrong target stops the trial. A helper that just relocates all queries into the driver fails the independence criterion.

### 2. A skipped function is different from a valid instantiation

[Kani #4876](https://github.com/model-checking/kani/issues/4876), filed by @CYJ904, reports 1,581 functions skipped in one standard-library run. The issue also describes classification errors. This is a reported skip count, **not an estimate of recoverable coverage**.

At [lines 1000–1019](https://github.com/model-checking/kani/blob/9bf41c80c4f6aa222b437f0bcf80d15c632b2867/kani-compiler/src/kani_middle/codegen_units.rs#L1000-L1019), Kani rejects unsupported const parameter types before the retained-constant check. The frozen edit touches neither that branch nor value selection. Even after relaxing the first check, identifying a parameter-dependent assertion does not certify a value. For example, guards requiring zero and nonzero both count as dependent while accepting disjoint values. This reasoning concerns the classifier bit alone. It establishes no impossibility for a richer analysis.

[Public generic metadata](https://github.com/rust-lang/rust/blob/137d1d49458b73b7b85d2c1599d8730886d65e47/compiler/rustc_public/src/ty/tys.rs#L1200-L1216) records a const parameter and default status. The [conversion](https://github.com/rust-lang/rust/blob/137d1d49458b73b7b85d2c1599d8730886d65e47/compiler/rustc_public/src/unstable/convert/stable/ty.rs#L673-L714) iterates own parameters and stores parent metadata separately. That record alone lacks the declared const type. Exhaust existing typed query routes before proposing any change. Measure functions newly verified with independently admissible inputs, new aborts and displaced skips. Keep this as a separate user problem.

## The frozen comparison

- [Exact 23-line patch](../review/candidate.patch), Git blob `cf968ad01c8026eab4bdb6d8e7b82b251cb42f99`. [Contract](INTERFACE.md) covers a valid after-analysis item handle within one session. Preserve converted operand order and multiplicity. Distinguish an unavailable body, trivial constant or absent list (all mapped to `None`) from an available empty list. Uncomputed lists lack direct test coverage.
- [Kani migration](../integration/migrate.py) replaces a single read. It keeps internal body availability, MIR dispatch, traversal, substitution, flag checks, kind checks and conversions. A body the walk never enters differs from an unavailable list on an entered body. Earlier broad access hit trivial-constant assertions. [A3](A3_BOUNDARIES.md) documents the intrinsic availability transition.
- [Stock control](A5_REPRODUCTION.md) compares stock/original, patched/original and patched/migrated. All three yielded 22 successes, one expected overflow failure and nine skip entries in the selected regression. [Smallvec](A4_COMPLETE_RESULTS.md) yielded 11 successes and one expected failure per observation. Primary migrated/stock wall ratios for build, cold and warm runs were 1.016, 0.963 and 0.986. Six matched blocks, no accepted overhead limit. Preserve the separate duplicate and earlier failed block.
- [Separate inline-kind prototype](INLINE_CONST_SEMANTICS.md) matched 1,010 root classifications under a privileged worklist. Withholding that distinction added 103 conservative positives per 499 real roots per revision. These counts describe classifications. Smallvec measured the original candidate only.
- [The upgrade replay](TRANSFER_5344.md) retains all four surrounding edits. A [historical provider fix](https://github.com/model-checking/kani/pull/4848) also affects retained traversal. No avoided labor established.

## Human decisions

| Perspective | Public evidence of relevance | Decision still needed |
|---|---|---|
| Kani | @carolynzech reported #4252. @feliperodri contributed [#4820](https://github.com/model-checking/kani/pull/4820) and opened [#5344](https://github.com/model-checking/kani/pull/5344). @acearyanarun authored [#4981](https://github.com/model-checking/kani/pull/4981). | Which task matters today, what constitutes the right result, and which failure or maintenance burden justifies change? |
| Compiler | The [accepted publication goal](https://goals.rust-lang.org/2026/rustc-public.html) names Makai (@makai410) as contact and Celina G. Val (@celinval) as champion. [#266](https://github.com/rust-lang/goals/issues/266) is for status updates only. | Who owns the relevant semantics? Is the current public behavior supported for this use, including order, availability and cost? |

These roles establish relevance only. Obtain the two perspectives separately. If the existing interface suffices, favor a consumer-only trial. If no independently valued task emerges, retain the accessor as a case study. [Rust policy](https://forge.rust-lang.org/policies/llm-usage.html), [Kani guidelines](https://github.com/model-checking/kani/blob/9bf41c80c4f6aa222b437f0bcf80d15c632b2867/CONTRIBUTING.md) and [private governance](REVIEW.md) apply to different decisions. This brief is private AI-assisted analysis. No external outreach, review request or submission.
