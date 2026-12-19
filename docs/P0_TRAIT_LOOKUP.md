# P0: independent trait-lookup consumer — frozen experiment

Private, AI-assisted research, registered 19 December 2026. No upstream submission.

## Demand and contract

Kani issue #4252 documents duplicated trait member resolution and internal compiler dependencies. Its source at Kani revision 9bf41c80c4f6aa222b437f0bcf80d15c632b2867 implements a member-name predicate using direct compiler access. Actual maintainer demand and exact intended behavior are pending human confirmation.

**Task:** Given a session-valid public TraitDef and a previously parsed member spelling, return the declared associated item or an explicit missing or ambiguous result. Do not select an implementation or resolve arbitrary Rust paths.

**Provider:** Unmodified stock rustc_public on Rust 137d1d49458b73b7b85d2c1599d8730886d65e47 (2026-11-23) and a27f10be2667d9e20097e243fd5e9c25c6b5c7fe (2026-12-14).

**Restricted component:** trait-lookup/lib.rs is an independent rlib linked with only rustc_public. Permitted capabilities: associated item enumeration, typed names and public handles. The driver owns parsing, source oracle and later implementation selection. No privileged compiler query, source text, target answer or privately derived candidate list enters the restricted component. This is an import-checked boundary, not a sandbox.

**Reference:** trait-lookup/driver.rs independently implements Kani's internal def-path final-segment predicate. The endpoint is exact internal target identity within one session, plus missing and ambiguous outcome counts. Cross-version DefIds are not compared. Old implementation matching is not a proof of intended language semantics.

## Frozen tests and rejection criteria

- Four local traits with methods, generic methods, associated consts/types, a raw identifier, Unicode, duplicate spelling across traits and missing members.
- At least one external core Iterator trait. Its absence is an explicit coverage failure.
- At least 70 item/name comparisons per pin, with nonzero positive and negative controls.
- Any different selected identity, unexpected ambiguity or missing trait fails the gate.
- Capture public/internal enumeration counts and synthetic unnamed items separately.
- Python mutation tests reject missing rows, incorrect targets, mismatched counts and absent controls.

The test excludes path parsing, hygiene, impl selection, generic instantiation, attributes, full Kani verification and all maintenance-saving claims. Human acceptance and the S1–S5 outcomes remain open.

## Method and follow-through

The private workflow builds unchanged rustc_public from pinned Rust sources and compiles the consumer as a separate library using only an explicit public extern. A separately compiled privileged driver checks the original Kani predicate. Output is preserved. The lexical import scan supplements the build check; it is not a security guarantee.

If both profiles pass, audit both actual Kani callers and every retained internal conversion, then obtain a human Kani maintainer's own answer about desired semantics, utility and budget. Existing public APIs should be preferred over new provider obligations when sufficient. Original 23-line retained-constant candidate stays frozen.
