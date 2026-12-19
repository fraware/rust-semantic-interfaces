# P4 — real Kani and CBMC across the proposed December toolchain

Private registration · 19 December 2026. **Kani PR #5344 is not landed.** This is a retrospective, already-exposed upgrade stress test, not the prospective first landed toolchain transition defined in NEXT_TRANSITION.md.

## Exact comparison arms

The two new arms use the proposed Kani head e5998cb6b4294dc57ae6c0f9fa95474832b7c632 and Rust nightly-2026-12-18 (rustc 78147363537551730187a46a130ed2bc2b08a8bd). One arm retains the proposal's original resolver, and the other applies the *identical two-site P1 transform* to that resolver, whose original SHA is unchanged from the earlier Kani main. The declared Charon submodule, locked Cargo dependency graph, Kani development builder and CBMC 6.11.0 are used unchanged within each pair. The provider rustc_public source receives no modifications.

The separate November arms were already pre-registered in P2_KANI_E2E.md on the Kani main 9bf41c8 and the November 23 toolchain; those runs were executed separately. If their final exact-harness selection succeeds, comparison across the historical and proposed binaries constitutes a four-arm task-relative observation. No automatic claim of an independently controlled four-arm randomized experiment is made, since the base and proposed arms were not executed as a single blinded campaign.

## Corpus and endpoint

The tests use *exactly the same original four upstream fixture blobs* and ten selected positive harnesses as P2, including duplicate trait method names, supertraits, generics, and trait function contracts. They also execute the identical one-line deliberately wrong stub return assertion, expected to produce a real CBMC counterexample. Full source blobs are recorded in trait-lookup/e2e_cases.py; each proposed blob was independently checked against the pinned proposed head before this experiment.

**All harnesses use Kani's explicit --harness NAME --exact selection**, because a prior baseline test established that substring matching otherwise selects both qualified_default_contract and unqualified_default_contract. This is a disclosed selection-method correction; it does not change harness content or expected outcome. No after-the-fact subset selection is allowed.

Each positive harness needs a zero status, exactly the intended harness, one actual individual SUCCESS property check, and one final SUCCESSFUL verdict. Each intentionally failing harness needs a nonzero status, a FAILURE property check and a final FAILED verdict. The input fixture SHA and negative mutation must match across the two proposed arms.

## Failure interpretation

Compile failure in the original proposal arm means the provider baseline is unavailable, not a bug caused by the refactor. A failure only after the two-site change requires an investigation of that exact source and name semantics. A failing negative control invalidates the outcome oracle even if positive tests pass. No missing or failed fixture is dropped; original logs and source diffs are archived.

A successful outcome would support selected end-to-end Kani verifier preservation under the *proposed* compiler upgrade, not ecosystem adoption, compiler soundness, future SemVer compatibility or net maintenance savings. Human review and public contribution eligibility are separate open gates.
