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


## Executed result — 19 December 2026

**Passed:** [CI run 50495136671](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50495136671), job 155806138186, evaluated private source [90aa287f](https://github.com/fraware/rust-semantic-interfaces/commit/90aa287f968135605f06e7ac5bc9f55fe0e07450). The proposed Kani source and exact December Rust compiler were pinned, and the original and modified resolver both built and executed real Kani and CBMC. Each of the two proposed arms passed the original ten positive harnesses and observed one expected FAILED verifier outcome from the deliberately incorrect assertion. All eleven outcome records matched across the pair, with no case removed.

Thirteen Python mutation/result-acceptance tests passed. Kani compiler executable SHA-256: original 271850ff52c579635026cc09aedcfd54cc9260e5ec38fdf845229900a5482dec, modified 3b915be08281ab454b28f909df27026354d72eb6ef43db5c6a180b4f39948733. Binary hashes differ, indicating two distinct outputs in the observed builds.

GitHub artifact 17312975975 contains raw logs, per-harness exit codes, exact source and toolchain pins, CBMC version, both binary digests, source diff and verifier comparison. GitHub-advertised ZIP SHA-256 5481c0ee8a6e3bad6f96a37ca5ef9865a83cb835e87ea95eecb3afde1b4ab6b0; size 73,704 bytes. This is a provider-advertised digest until verified against independently archived original bytes.

**Combined task-relative observations:** November P2 completed ten real positive proofs and one deliberately failing control on each of two source arms; proposed December P4 did the same. Across the four arms, the same ten pre-registered positive tasks and one negative control yielded 44 expected outcomes in total. These are highly correlated repeated uses of one fixed regression corpus, not 44 independent scientific replications. A cross-run raw ZIP audit would separately establish the joint artifact-level identity check.

The PR remains unmerged; the prospective first landed transition is not thereby selected. No person has reviewed or adopted this refactor externally, and no avoided upgrade repair labor was measured. The remaining independent gates are human task-owner validation, a supported lexical/typed name contract, and real maintenance impact on landed evolution.
