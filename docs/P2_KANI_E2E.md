# P2 — real Kani verifier semantics across an existing public trait lookup

**Private preregistration, 19 December 2026.** This is an independently motivated regression family from the pinned Kani source. The chosen individual cases and assertions were frozen before first execution. Research scope: retain task correctness during the two-site trait member lookup refactor with no compiler provider change. This is not a prospective compiler upgrade experiment, proof of general equivalence or human adoption.

## Exact inputs and matched arms

Kani upstream commit: 9bf41c80c4f6aa222b437f0bcf80d15c632b2867. Original resolver Git blob: f596a18456566af93a404c4fd57d439c5d759a06. Modified resolver produced by pinned trait-lookup/patch_kani.py (P1): 0595450771393c20568f541505342c825f58dd98. Rust nightly-2026-11-23 commit 137d1d49458b73b7b85d2c1599d8730886d65e47. CBMC 6.11.0 from pinned Kani kani-dependencies. Install all original Kani rust-toolchain.toml components. Other Kani compiler and library code, lockfile, standard library and proof tests are not modified.

Arms:
- A: unmodified compiler built by Kani's own build-dev command, original pinned source.
- B: same checkout, isolated exact resolver source refactor (two helper functions), rebuilt by Kani's own build-dev; compare compiler executable digest and preserve build logs. Both use the same test and toolchain input.
- No new Rust compiler accessor or contract. The original 23-line experimental retained-const patch is absent from both arms.

This same-checkout sequential design controls most toolchain variation, but build-cache interactions and nondeterminism remain possible. A third fresh reversed-order replication or a human independent reproduction would strengthen the conclusion. Same compiler build success alone is not accepted.

## Frozen primary tests

The full manifest and original source SHA objects are in trait-lookup/e2e_cases.py. Every test is a real pre-existing regression in the pinned Kani repository:

- tests/kani/Stubbing/stub_trait_method.rs (source blob 83f4f74c...): three individual proof harnesses, disambiguating identical method names from different traits.
- tests/kani/Stubbing/stub_trait_supertrait.rs (3793e0ad...): two individual harnesses, verifying supertrait and subtrait stubs.
- tests/kani/Stubbing/stub_generic_trait_function.rs (1a817f3d...): one individual generic trait method stub harness.
- tests/kani/FunctionContracts/generic_trait_method.rs (7d5bc322...): four harnesses covering trait contracts, unqualified/qualified default generic arguments and verified stubs.

**Ten pre-selected positive harnesses per arm**. Each is invoked individually through the actual Kani driver with flags from its original test comments, with the CBMC backend active. To accept a positive result, demand exit code 0, the exact selected harness, an actual individual proof check with SUCCESS status, and a final SUCCESSFUL verification verdict.

**One disclosed negative control per arm:** an exact single-string mutation of the first pinned upstream stub regression, changing the expected stub return from 1 to 999 in its first proof harness. The original test file is preserved. Require a nonzero exit, an individual property FAILURE, and an overall FAILED verdict. This tests that the harness result checker detects an actual refutation. It is not a pre-existing upstream regression and should never be labeled as one.

## Failure and reporting rules

Pin-check all input Git objects before compiling and before running; reject source drift and duplicates. Preserve binary digests, exact commands, per-harness stdout/exit codes, all failed attempts, and artifact digests. Cross-arm equality means matching selected harness names, input hashes, statuses and nontrivial final verdicts for all eleven cases. Never compare logs byte-for-byte as a substitute for semantic outcomes. Do not equate an expected-failure exit code with a correctly detected counterexample; demand explicit property evidence.

Compile/link failure, missing CBMC, unsupported Kani flag, source mismatch, unverifiable selected harness, vacuous verification, timeout or unknown outcome fails the corresponding gate and is reported as an error. No silent corpus change or success-only subset.

## Exit and limits

A passing run establishes selected real Kani+CBMC end-to-end equivalence across two source arms in a single pinned toolchain for ten upstream positive harnesses and one deliberate negative control. It does not establish Kani verifier soundness, complete Rust path-resolution semantics, adoption, compatibility across future Rust revisions, or maintenance savings. A failing run must be diagnosed against its own source and stage; it does not automatically implicate the public name interface.

Independent human review and the real Kani/rustc_public owner acceptance gates remain open. No upstream or public action from this AI-assisted private research branch.


## First execution and selection correction — 19 December 2026

Initial [run 50494577696](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50494577696), at private source a5adf492a8f0715432f96a01b7e9610298a8aef8, compiled the original Kani binary, installed CBMC and completed **eight** registered positive harnesses with SUCCESSFUL verdicts and individually successful property checks. The ninth requested selector, `qualified_default_contract`, also matched `unqualified_default_contract` because plain `--harness` is a substring filter. The independent result checker rejected the unexpectedly selected two harnesses. This is a **selection failure**, not a negative verifier result or demonstrated regression in the public interface; the modified Kani arm had not been reached.

The pinned Kani source explicitly supports `--exact` with `--harness` for fully qualified names (crate-root names for these fixtures). The retry changed only the harness selection argument by adding `--exact` in the runner, leaving all ten registered upstream fixtures, hashes, proof harness names, expectations, toolchain and negative mutation identical. The initial failed run and original artifact 17312008342 (advertised digest sha256:88d661e13467920b04867781fb63f86866b3f6c57afb6516fd180e6f03625dcd) are retained. The corrected run is a new execution, not a reinterpretation of the failed raw output. No conclusions are drawn about the second arm until that execution completes.


## Final exact-harness execution — 19 December 2026

**Passed:** [CI run 50494919158](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50494919158), job 155805472201, evaluated source [200c96b](https://github.com/fraware/rust-semantic-interfaces/commit/200c96b4528ff450b3d2f579a68d3d46343d660f). The only test-selection change since the unsuccessful first run was to use the independently documented Kani exact-match mode, \`--harness NAME --exact\`. All original case files, Git hashes, acceptance conditions and negative mutation were unchanged.

- The original pinned Kani binary passed ten selected upstream proof harnesses, and its deliberately incorrect stub assertion produced an actual FAILED verification with a failed property and nonzero exit.
- The two-site public-interface resolver was compiled and the modified Kani binary passed the same ten proof harnesses; the same deliberate error was also refuted.
- All eleven selected outcome records matched across both arms; strict single-harness, property-status, final-verdict and source-hash checks passed. Thirteen Python negative-control tests passed.
- Original compiler SHA-256: b5eea81314057506fec213eff84c997e2f3c12ae006d22d5b0fc7b3a6c567245.
- Modified compiler SHA-256: e99007b76bcb28b807364ca3874bc6c7248e2782463f07e3fd689500201f1352. The binaries are distinct.
- Original workflow artifact: GitHub ID 17312113904; advertised ZIP digest SHA-256 7ff2c6697d81d942f1bccf2abd795737eff3c15e68dddd034848d15580092dcb; 72,469 bytes. Independent archival byte verification will be reported separately.

**Limitation:** same toolchain, two sequentially compiled Kani source arms on one runner, ten fixed real upstream regression harnesses and a disclosed intentionally failing assertion. This establishes selected end-to-end Kani+CBMC result preservation, not a population-wide soundness or completeness claim. Prior selection failure [50494577696](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50494577696) and its artifact remain preserved.
