# E3 — clause evaluation scope

Private AI-assisted research; stacked draft, hold merge.

## Hypotheses (before execution)

1. For an associated method, filtering out the parent chain may yield a positive answer for a substitution rejected by the complete instantiated clauses. [Pinned GenericClauses::instantiate_into](https://github.com/rust-lang/rust/blob/a27f10be2667d9e20097e243fd5e9c25c6b5c7fe/compiler/rustc_middle/src/ty/generics.rs#L416-L465) explicitly recurses into the parent.
2. Const generic arguments in a declared trait bound affect clause evaluation.
3. A generic-dependent constant assertion may pass metadata emission and the complete clause check, but fail during code generation (E0080). The experiment observes required-constant counts through rustc internals, without explicitly evaluating candidate constants in the driver. See [Kani's current separate precondition handling](https://github.com/model-checking/kani/blob/5cc279ed661517b473331148347c7c8c72523c9e/kani-compiler/src/kani_middle/codegen_units.rs#L648-L708).
4. Ground owned and static-reference examples should satisfy a static bound; open contextual lifetime examples are source-only scope tests. No erased lifetime or unvalidated reference enters the driver. No claim that solver evaluation discharges all region constraints.

The candidate operation is a narrowly scoped *instantiated clause evaluation*, not complete instantiation validity. "No errors" is an observed solver outcome, not a soundness theorem. Source compiler and internal driver are not independent semantic authorities. Ten cases, eight ground driver rows, two contextual source-only controls; metadata and object compilation are kept distinct. Expectations are fixed before CI. The control module must pass both stages. Negative observations require the expected diagnostic discriminator and primary source location. No compiler source or downstream code modified.

## Next gate

If the observations support the hypotheses, specify the smallest interface that replaces the concrete Kani call site while preserving parent clauses, non-trait clauses, explicit input restrictions and ambiguity semantics. Independently investigate the public availability of required-constant inspection; do not merge those two operations prematurely.
