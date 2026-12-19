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


## Executed observations — 19 December 2026

**Final frozen source:** private branch head c79b70ae37b397ae21389a40221fda4d537d1e3e. [Successful two-pin run](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50479145505), jobs 155757230880 (November 23) and 155757230676 (December 14). Both succeeded, including six Python negative-control tests per job. These are two pinned compiler profiles applied to the same designed fixture, not 140 statistically independent examples.

| Metric | November 23 | December 14 |
|---|---:|---:|
| Trait definitions | 5 | 5 |
| External traits | 1 | 1 |
| Exact selected/absent outcomes | 70/70 | 70/70 |
| Positive matches | 13 | 13 |
| Missing matches | 57 | 57 |
| Ambiguities | 0 | 0 |
| Wrong IDs | 0 | 0 |
| Typed-name-only discrepancies | 2 | 2 |
| Explicitly unnamed synthetic items observed | 0 | 0 |

The external core-owned Iterator trait is printed as std::iter::Iterator. Ownership is obtained from the public CrateDef::krate() API, not inferred from a textual prefix. The API also supports Crate::trait_decls() for explicit external enumeration. This is a concrete warning against identifying semantic ownership solely from printed paths.

**A genuine negative result:** For the raw identifier declared as r#async, AssocKind::Fn.name reports async, whereas Kani's original def-path comparison distinguishes async from r#async. Typed names alone incorrectly accept the first spelling and reject the second. The corrected library uses the publicly exposed fully qualified DefId::name() for its final member spelling, gated by typed item kind to exclude unnamed members. It then exactly matches the source reference in both profiles. The correction introduces a dependency on public definition-name formatting, whose long-term compatibility policy requires provider review. The typed-only failure was observed before the correction; the corrected run is an exploratory repair, not an unseen prospective replication.

**Raw evidence:** November artifact 17306272059, API digest sha256:8c60e6a52385efe232727e41a2c1ef7dd9767eaa66955daa0c3761e8f3d4459e (3,254 bytes); December artifact 17305989453, API digest sha256:011dbed8d7d3896edf40d032f5b9d524336d35d255f914e76d126a8914fa9634 (3,253 bytes). GitHub reported both available, and workflow logs were inspected. Their raw ZIP bytes have not been independently downloaded and rehashed during this work.

**All preceding failed workflows:** 50478842945 (missing macro driver imports); 50478910160 (typed raw-name mismatches and absent external-coverage test); 50479010178, 50479021431 and 50479024740 (intermediate corrections, including external trait selection). All five runs have recorded artifact identities and remain separate failures. Original classifier, compiler API, private main branch and human acceptance record were not changed.

### Decision

This is **task-scoped evidence for independent public-interface consumption**, including a failure-induced correction. It addresses a meaningful portion of Kani #4252 but is not end-to-end Kani integration. The driver has privileged authority and the task receives a selected public trait handle from that driver. The implementation chooses an item in a known trait; it does not independently discover traits or choose an implementing function. Call-site migrations, performance budgets, maintainer decision and net maintenance savings are open.

Next human gate: determine whether the public DefId::name() spelling contract is appropriate, whether item namespaces and synthetic items need explicit error states, and whether Kani maintainers value replacing this particular internal name lookup. No public comment or code submission was performed.
