# E4 — preserve required-constant obligations

**North star:** the smallest intervention that measurably enables independent trustworthy innovation. Private AI-assisted research, not an upstream submission. Hold merge.

## Selection

E2/E3 established that complete declared clauses do not establish successful code generation. At the pinned compiler, [internal MIR](https://github.com/rust-lang/rust/blob/a27f10be2667d9e20097e243fd5e9c25c6b5c7fe/compiler/rustc_middle/src/mir/mod.rs#L268-L284) retains required constants; [public Body conversion](https://github.com/rust-lang/rust/blob/a27f10be2667d9e20097e243fd5e9c25c6b5c7fe/compiler/rustc_public/src/unstable/convert/stable/mir.rs#L18-L65) omits them. [Existing ConstOperand conversion](https://github.com/rust-lang/rust/blob/a27f10be2667d9e20097e243fd5e9c25c6b5c7fe/compiler/rustc_public/src/unstable/convert/stable/mir.rs#L411-L425) retains span, type annotation and constant; the existing public UnevaluatedConst retains definition, generic arguments and promoted index.

Current [Kani body_has_generic_const_block](https://github.com/model-checking/kani/blob/5cc279ed661517b473331148347c7c8c72523c9e/kani-compiler/src/kani_middle/codegen_units.rs#L575-L596) consumes required constants directly, including generic arguments. Its larger transitive analysis also uses internal definition classification, type flags, substitution and MIR traversal. Exporting operands would remove one information-extraction dependency, not automatically migrate the complete checker.

A projection-only interface is potentially smaller than a new solver operation: it adds no solver outcome semantics. Investigate a read-only per-definition accessor returning an optional list of existing public operands. An unavailable body/list is distinct from an empty list. Do not expose a detached list as a guarantee about transformed or synthesized MIR. Scope is the source compiler's selected body and current callback session; handles are not stable cross-session IDs. No claim of independent conformance proof or nonfatal constant evaluation.

## Experiment

The prototype adapter still uses compiler internals to access the list and existing stable conversion. It does not patch rustc or call const evaluation. Compare unevaluated constant identities (definition, arguments, promoted index) with those seen by the existing public MIR visitor. A missing identity is a witness about this traversal, not proof that all possible public APIs are insufficient. Compile nine independent calls at metadata and object stages, object optimization levels 0 and 3 (fixed MIR optimization level 3), with three shared controls. Predeclare the expectation that even an optimized-away assertion retains a required obligation. If the compiler disagrees, preserve the failure and investigate semantics rather than relabel it.

Required constants are body-local. The wrapper's body can have an empty local list and still fail during code generation through its callee. A local list is not a transitive obligation inventory. For a complete downstream operation, preserve call-graph and substitution semantics as separate concerns.

Acceptance: demonstrate a real information loss in public traversal and feasible projection, or reject this candidate with evidence. No new production public API, no soundness claim, no actual Kani migration in E4.
