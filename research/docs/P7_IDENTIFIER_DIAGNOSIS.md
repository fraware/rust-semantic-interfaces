# P7 — frozen diagnostic of Kani raw-identifier name resolution

**Registered 19 December 2026 after the P6 baseline failure; internal project acceptance.**

P6 presented a new investigator-designed Rust fixture containing fully qualified raw-identifier method stubs. Both *unmodified* Kani compiler baselines rejected those stubs before any migrated resolver or CBMC verification was executed. This follow-up determines the actual textual mismatch in Kani's original source; it does not change semantics or reclassify P6 as a success.

## Pinned source and comparison

Old Kani commit: 9bf41c80c4f6aa222b437f0bcf80d15c632b2867, Rust compiler 137d1d49458b73b7b85d2c1599d8730886d65e47 (nightly-2026-11-23). Proposed, unmerged Kani #5344 commit: e5998cb6b4294dc57ae6c0f9fa95474832b7c632, Rust compiler 78147363537551730187a46a130ed2bc2b08a8bd (nightly-2026-12-18). The resolver source has pinned identical Git blob f596a18456566af93a404c4fd57d439c5d759a06 on both Kani commits. The P6 Rust fixture is exactly Git blob 1ad792a08d941ed28dc18abe0765eafbc3d5404d and must remain unchanged.

Build Kani from source with no P1 public-interface migration. Its original resolver receives only two read-only diagnostics in the existing stable and legacy trait lookup bodies, reporting the caller's requested spelling, candidate associated item paths and the compiler item symbols for requests containing async. The source-diff is constrained to one file and exact anchors. Neither stubbing behavior nor expected failure is modified.

Run the original P6 raw_alpha_only harness via Kani's exact harness selector, enabling its existing stubbing option. The **expected control** is the same nonzero stock Kani compilation error from P6: the raw-identifier qualified stub cannot resolve its trait method. The **diagnostic gate** requires at least one P7_STABLE or P7_LEGACY runtime line from the actual original Kani resolver on both pinned compilers, plus source hashes, compiler identities, recorded stderr and exit code. Absent trace or unexpected successful compilation interrupts the diagnosis and is not reinterpreted as passing.

## Interpretation and boundaries

The logged names determine which hypotheses are supported: e.g. requested r#async versus a candidate path or symbol with a different spelling. Differences must be read from actual original runtime log text; the plausible explanation is not a verified cause before execution. The printed definition path and raw identifier symbol can carry different formatting policies. A separate minimal repair experiment is justified only after diagnosing this difference and preserving P6's frozen baseline outcome.

The retained-constant Rust API candidate remains frozen, and no new public compiler method is authorized. This is a new post hoc diagnosis, not a held-out replicated compiler-version transition or proof of a generally sound Rust name resolver. The team owns internal technical acceptance; there is no public upstream submission or external reviewer claim.


## Executed P7 result — 19 December 2026

**Passed as a diagnostic, with the original negative condition reproduced.** The private [CI run 50502803132](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50502803132) succeeded in both exact toolchain matrix jobs. Five source-diagnostic mutation controls passed per job. It built the original Kani resolver at both pinned compiler revisions with only the two source-level read-only diagnostics. The instrumented source generated identical Git blob 4dd7f833bf0ab0ff191d66594c301308f50d18e1 on both pins, from original blob f596a18456566af93a404c4fd57d439c5d759a06.

The requested and candidate name fields were directly observed in Kani's original runtime stderr as follows, in both compiler pins:

- Requested member spelling: r#async.
- Internal candidate trait Alpha: item path Alpha::async and compiler item symbol async.
- Internal candidate trait Beta: item path Beta::async and item symbol async.
- Other available Alpha associated items were Output, LIMIT and café.
- The original attribute resolver failed with its previous error saying it could not find r#async in Alpha or Beta.

There were no P7_STABLE markers in this selected original qualified trait lookup; the diagnosed route reaches the legacy trait lookup directly. That absence does not prove the stable helper is dead globally. The previous P5 instrumented *migrated* legacy route delegates to stable and independently demonstrated exposure of both functions on selected tasks.

**Conclusion supported by actual source and logs:** the original Kani legacy helper compares the printed final candidate path component against the raw spelling that includes r#, yielding a false missing-item decision in this selected case. This is a demonstrated intra-Kani name-representation mismatch on each pinned compiler, not a rustc_public API information deficiency. A localized raw-spelling normalization within Kani is a justified *new* experimental intervention and must be tested separately from P6/P7 evidence. Other name-resolution behavior and all Rust symbol namespace cases remain outside this causal diagnosis.

The two original GitHub Actions artifacts were preserved with provider-advertised ZIP hashes: November artifact 17315592742, SHA-256 6797f2edb84909357716070142d7123797fed69bff3cb759a0f47501f08b4df5, size 9,123 bytes; proposed December artifact 17315284432, SHA-256 ac724aa09cf9a4eef3466b6c034ee8e9bd638cd4f1c1d746d290d7bfe471de90, size 9,400 bytes. Independent durable archive integrity verification should be recorded separately; the diagnostic CI pass alone does not establish archiving.
