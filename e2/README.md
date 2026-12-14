# E2: predicate boundary experiment

Private AI-assisted research. Stacked on draft PR #1; hold merge.

## Source audit at fixed revisions

- [Kani predicate validation, lines 504–520](https://github.com/model-checking/kani/blob/245709373965fcb78209135822cbafb59c08d036/kani-compiler/src/kani_middle/codegen_units.rs#L504-L520): instantiates all function predicates, registers obligations in an empty parameter environment in PostAnalysis mode, evaluates with errors on ambiguity. A single trait query does not replace this call site. The separate candidate enumeration and const-parameter handling are outside this experiment.
- [TraitRef constructors and queries](https://github.com/rust-lang/rust/blob/a27f10be2667d9e20097e243fd5e9c25c6b5c7fe/compiler/rustc_public/src/ty/tys.rs#L1153-L1198): public representation includes all generic arguments; try_new tests only the first argument kind. No satisfaction operation here.
- [FnDef methods](https://github.com/rust-lang/rust/blob/a27f10be2667d9e20097e243fd5e9c25c6b5c7fe/compiler/rustc_public/src/ty/def.rs#L93-L140): exposes generic declarations but no full predicate evaluation on this type.
- [Upstream driver test](https://github.com/rust-lang/rust/blob/a27f10be2667d9e20097e243fd5e9c25c6b5c7fe/tests/ui-fulldeps/rustc_public/smir_internal.rs): run_with_tcx! establishes the callback context.
- [Instance resolution](https://github.com/rust-lang/rust/blob/a27f10be2667d9e20097e243fd5e9c25c6b5c7fe/compiler/rustc_public/src/mir/mono.rs#L125-L133) is a different operation; no claim it checks arbitrary invalid instantiations. We do not call it with unvalidated inputs.

## Experimental question

Does filtering the instantiated predicates to trait clauses preserve the full predicate check on six fully instantiated type-only cases? The associated-type mismatch is a predeclared counterexample candidate. The source probes independently exercise compiler type checking, not independent semantics. The internal adapter uses the same general reasoning pattern as Kani, not Kani itself. Public TraitRef observations concern representation and constructor behavior only; malformed references never enter the solver.

The check is not a proposed public API or proof of soundness. All outcomes remain hypotheses until CI runs. No claim that all public methods were exhaustively audited, that a public query is impossible, or that Kani migration is complete. No lifetime/const/parent-chain coverage in this experiment. Next steps: inherited predicates, region obligations, and compare alternative existing APIs only within documented preconditions.

The pinned nightly distribution must match the full compiler commit. Installation, driver compilation, and source/driver observations are distinct gates. Retain raw output even on failure.

## API drift correction
The [current Kani implementation at `5cc279ed`](https://github.com/model-checking/kani/blob/5cc279ed661517b473331148347c7c8c72523c9e/kani-compiler/src/kani_middle/codegen_units.rs#L533-L556) uses `clauses_of`, `skip_normalization`, and `TraitErrors::no_errors`. The pinned Rust source declares `clauses_of` rather than the older `predicates_of`. The driver tracks the newer API. The experiment hypotheses and cases are unchanged. This is an adapter compatibility correction, not a semantic outcome adjustment.
