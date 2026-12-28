# Kani #5344 — observational compiler-evolution case

**Screened 19 December 2026. Status: open upstream pull request, not a merged repair history.** This is an independently developed source of maintenance evidence for the Rust semantic interfaces project.

## Fixed source identity

- Upstream [Kani PR #5344](https://github.com/model-checking/kani/pull/5344): November 23 → December 18 nightly toolchain catch-up.
- Exact base commit: `9bf41c80c4f6aa222b437f0bcf80d15c632b2867`.
- Exact proposed head: `e5998cb6b4294dc57ae6c0f9fa95474832b7c632`.
- PR opened December 18; 25 proposed commits (24 nightly changes and a merge update), 32 modified paths, 167 added and 114 deleted lines reported by GitHub at the frozen snapshot.
- Target `kani-compiler/src/kani_middle/codegen_units.rs`: blob `6ba5c807d586e853891ffd2e1df2332e702c8085` at base and `fab0d810784566d9d11f235d2d2aedab290d444c` at proposed head.

## First exact source finding

The file contains the exact internal extraction `body.required_consts().iter()` in `fn body_has_generic_const_block`. **That function's bytes are identical across the two proposed revisions.** The PR changes four lines in this file: an `OutputType` import moves into `rustc_session::output`, and three patterns accommodate the new by-value `Ty::kind()` API. None changes the `required_consts` extraction itself.

The PR description lists additional adjustments throughout code-generation backends, MIR storage and projections, vtable query return types, ABI `Primitive::Bool` handling, and an autoharness expectation change following removal of intrinsic placeholder MIR. Those are genuine proposed compatibility changes; this private audit does not independently reproduce the author-reported test suite, nor assign labor estimates to them.

**Negative result:** this proposed upgrade contains no direct repair to the narrow extraction that our 23-line accessor replaces. We cannot credit the accessor with avoided work here. Several other internal dependencies remain in the migrated Kani design. This case supports the relevance of provider evolution while challenging the assumption that one metadata endpoint meaningfully insulates consumers from an upstream toolchain update.

## Automated verification

A revision-pinned, read-only `evolution/upgrade_audit.py` uses GitHub's immutable blob API and pull-request file/commit lists. It rejects source, commit or file-count drift, verifies Git blob object identities, checks the exact classifier slice for byte-for-byte equality, and audits changed lines separately from patch context. Negative-control unit tests exercise ambiguous/missing function bodies, an altered extraction line, malformed patches and Git object identity. Its CI output is stored as a GitHub Actions artifact and referenced by the canonical register after successful execution.

## Limitations and future relevance

This case was **discovered before its protocol was frozen**, so it is retrospective observational evidence, not a prospective held-out study. The PR is still open; subsequent changes would require a new pinned case. Absence of an extraction edit is not evidence that no developer was inconvenienced, nor that the proposed accessor could never reduce future work. A code-diff comparison cannot establish counterfactual repair labor. Future evaluations should freeze the next chronological qualifying event before examining outcomes; include the owner-specific context, failing build or behavioral regression, both client variants, number of privileged dependencies affected and provider contract-maintenance effort.

**Decision impact:** stop inferring maintenance savings from source lines removed. Prioritize a confirmed independent consumer and an actual upgrade-repair control. Do not expand the public surface to address unrelated compiler churn unless a second separately motivated task establishes demand.


## Executed independent source audit — 19 December 2026

[Successful CI 50473843186](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50473843186) at experiment revision `6bed16394c47571db69f2b66e4b7fdd740545cff` passed all six source-checker negative controls, verified 25 proposed commits and 32 changed paths at the exact pinned PR revision, recomputed Git object hashes for the base/head source and compared the classifier body byte-for-byte (SHA-256 `503acefb73bb7f5f7feb51ed250acd7b98731346dd47c16b61fa9107e5ac5e15`). It identified four changed non-extraction lines in the surrounding target file: the `OutputType` relocation and three `Ty::kind()` access updates. No direct `required_consts` extraction change was present. Original successful artifact **17303408645**, advertised SHA-256 `7ce35ef35ab74305b2fd33a557a68e102a288c386ad2a52cfcef849f3713970c` (14,321 bytes), holds source-slice snapshots, proposed commit list, changed-file patch inventory and structured report. The initial workflow [50473806766](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50473806766) failed before the external audit because the GitHub token expression was escaped. The exact source assertions were kept; one workflow-token formatting correction yielded the successful rerun.

The audit is **retrospective**: PR #5344 was identified before this checker was authored. Its open-state proposed changes are not an already landed upstream update, and the matched compiler-client/consumer counterfactual has not been built. Source equality is not a measurement of engineering effort.
