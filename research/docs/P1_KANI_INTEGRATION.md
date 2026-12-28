# P1 — actual Kani resolver caller migration

Private research record, 19 December 2026. This is a task-motivated integration experiment based on independently documented Kani issue #4252, not a maintainer-reviewed contribution.

## Question and exact scope

Do existing stock public trait-item operations replace the per-candidate internal lookups in both actual Kani trait resolution helpers, preserving the selected existing compiler-unit-test results?

Target source is model-checking/kani at commit 9bf41c80c4f6aa222b437f0bcf80d15c632b2867, file kani-compiler/src/kani_middle/resolve.rs at Git blob f596a18456566af93a404c4fd57d439c5d759a06. Toolchain is nightly-2026-11-23, rustc 137d1d49458b73b7b85d2c1599d8730886d65e47. No changes are made to Rust or rustc_public. The 23-line retained-constant experiment stays frozen.

The transform has exactly two edits:
1. In resolve_in_trait_def_stable, enumerate public associated items and use the public definition-name final segment to match the spelling. The original implementation converted every candidate back to rustc internal state.
2. In resolve_in_trait_def, delegate to the public-based helper and convert only the selected definition back into an internal identifier. The source of a MissingItem error and the unresolved spelling are preserved.

Public definition-name formatting remains a dependency, and synthetic associated-member behavior is not separately covered by the P0 fixture. The rest of the resolver, parser, trait implementation resolution, generic instantiation and compiler internals remain untouched.

## Two-arm matched build protocol

Clean Git checkout at pinned Kani source and exact Charon submodule. Run the existing named resolve module unit tests using the pinned nightly and locked Cargo manifest. Then apply the exact source transformation and repeat the same test filter with the same target directory, toolchain and dependencies. Reject any source drift, other edits, missing test records, changed list, failed/ignored tests or compilation errors.

Outputs include exact original and revised test logs, exit status, compiler pin, source blobs and full patch. Python mutation controls test strict source identity and result-parsing failure behavior. A passing result means *only* compilation and selected Kani unit-test parity, not a verifier run, proof of Rust semantics, or a full resolver equivalence theorem.

## Limitations and gates

This is retrospective source integration, not the prospectively selected toolchain transition. External demand is documented by Kani #4252 but Kani and Rust interface owners have provided no independent response to this project. The split between source consumer and privileged driver is established in the separately compiled P0 experiment, while the actual integrated Kani compiler still uses rustc_private in its wider implementation.

If the build passes, the next meaningful acceptance test is an externally selected Kani end-to-end resolution/stub/contract regression. That test, and maintainer acceptance of the qualified definition-name semantics, are independent gates. Do not claim avoided maintenance work or publish upstream from this AI-assisted private branch.


## Executed result — 19 December 2026

**Passed, selected in-tree compiler test scope.** Final [CI run 50480049093](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50480049093), job 155759940005, at private Git revision 42460201d19d0c36fa21f4e9e4458ab0309a428b. The exact Kani source began at blob f596a18456566af93a404c4fd57d439c5d759a06 and after the two-site transform was blob 0595450771393c20568f541505342c825f58dd98. Python source-transform mutation suite ran 7 tests; outcome comparator ran 5 tests; both passed. The pinned original and transformed Kani compiler unit-test arms both built successfully, and all 18 selected named test results agreed and passed in each arm. The compiler source was unchanged outside the one resolver file; the old name-matching function survives for other independent call sites.

**Infrastructure failures preserved:** First run 50479710304 (source head 437b935e037704e541ade992f2ec36e7f25b64c9) failed in the untouched baseline compiler link step: libLLVM-23-rust-1.102.0-nightly was unavailable to the linker. The second run 50479856976 (source head 2192c20953cb2d068630e67744793c4ed82dae50) failed at the same baseline link. The successful run installed all components declared by the exact upstream Kani rust-toolchain.toml (llvm-tools, rustc-dev, rust-src, rustfmt) and set the native library path. No code-effect inference was made from either failed baseline; they are two infrastructure attempts, not failures of public lookup.

**Original CI evidence:** GitHub artifact 17306711245, advertised digest sha256:6d9254e8ba9d31fce31a39601814a3e54ca019ce6f29201bcfcc0cda65bd43ef, size 6,674 bytes. The artifact includes source diff, original/revised logs, component/compiler pins, comparison report and failure-control outputs. The digest is GitHub-advertised pending independent archive-byte verification.

**Interpretation:** This validates a narrow actual Kani refactor compiling and preserving 18 existing resolver unit tests on the pinned version, with zero new rustc_public API. It does not show changed autoharness stub/contract outcomes, arbitrary name resolution, upstream adoption, provider maintenance cost, actual human engineering time or a cross-version compatibility guarantee. The P0 public-only separately compiled client and the P1 integrated client are separate evidence types. A relevant Kani maintainer still needs to confirm the desired resolution semantics and value of this specific change.
