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
