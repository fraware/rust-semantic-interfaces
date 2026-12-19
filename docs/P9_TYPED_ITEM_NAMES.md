# P9 — semantic typed-name lookup versus formatted public definition paths

**Private research preregistration, 19 December 2026. Project-owned acceptance.** This is a task-motivated, *post hoc* alternative to the working P8 Kani raw-name repair, not a held-out evaluation or an upstream contribution.

## Why this follows the North Star

P0 showed that direct comparison of source spelling r#async to typed associated-item name async fails the old Kani *textual* predicate, while P7 showed the same mismatch defeats original trait stubbing. P8 repaired the known case with a source-local name-spelling adapter. However, the P1/P8 public resolver still queried DefId::name(), a formatted fully qualified definition path rather than a dedicated typed item-name semantic fact.

The stock Rust public interface already exposes AssocKind::Fn.name, AssocConstData::Named and AssocTypeData::Normal. The exact ty/tys.rs file providing those types is unchanged across the November 23 and December 18 pinned Rust compiler revisions: Git blob 6a41392d1c3e4287f19b794012664d2eaa54c3fd. This is source-level compatibility evidence, not a permanent published SemVer guarantee.

**Question:** Can we remove the dependence on public formatted definition paths from this selected Kani trait-member lookup while preserving the original real verifier tasks, using only existing typed public fields and normalizing query raw spelling within the consumer? This would reduce the amount of shared semantic presentation policy Kani relies on, for zero added provider API operations.

## Exactly matched source arms and compiler pins

- November Kani main 9bf41c80c4f6aa222b437f0bcf80d15c632b2867 on Rust nightly-2026-11-23 137d1d49458b73b7b85d2c1599d8730886d65e47.
- Proposed, unmerged Kani #5344 at e5998cb6b4294dc57ae6c0f9fa95474832b7c632 on Rust nightly-2026-12-18 78147363537551730187a46a130ed2bc2b08a8bd.
- Original resolver blob f596a18456566af93a404c4fd57d439c5d759a06 is identical across those Kani commits.
- **Arm A (path-public):** The previously P8-corrected, P1 public-interface Kani resolver at exact blob 764d99b132998c06f736558ddece910cf0ccb02f. It uses public DefId formatted names and the source raw-spelling adapter.
- **Arm B (typed-public):** The same resolver, same raw-spelling adapter in other remaining Kani path operations, but the selected public trait-member helper now compares the *canonicalized requested member spelling* with the typed AssocKind name. Anonymous constants and synthetic RPITIT types are excluded. The source transform is derived from the exact Arm A blob; it changes only kani-compiler/src/kani_middle/resolve.rs.

Kani's remaining compiler internals, parser, trait/impl search, generic instantiation and execution authority are unchanged. The typed-public change is not a new Rust API; it replaces one public observation with an existing, smaller semantic fact. The raw-name normalizer handles requested r# prefix, preserving exact names otherwise. This does not claim complete hygiene or namespace correctness.

## Frozen verification corpus and controls

For both source arms and both compiler pins execute:

- The six originally registered P6 adversarial harnesses from the unchanged independent fixture (Git blob 1ad792a08d941ed28dc18abe0765eafbc3d5404d), including four expected successful proofs, a deliberately wrong cross-trait stub leak, and a deliberately false original-result assertion.
- The ten original Kani upstream positive trait stubbing/contract harnesses from P2, with their separately mutated deliberately false assertion negative control. Exact upstream source Git blobs and harness selection are checked.
- The same Kani build-dev, rustc nightly components, pinned Charon, locked direct dependencies and CBMC 6.11.0.

Each arm therefore executes **14 positive and 3 intentionally false proof cases**, 17 verifier observations per arm. Across two compiler pins and two source arms, this produces 68 *correlated* case/arm records, with 56 successful proofs and 12 deliberately refuted controls as the preregistered target. The test corpus is not unseen relative to prior P2/P8 work; the new tested intervention is the typed-name observation boundary.

**Failure conditions:** missing selected harness, an unexpected compile or tool error, a vacuous proof, a wrongly accepted negative assertion, different results across two source arms, modified source outside the single resolver file, wrong pin or indistinguishable compiler executables. Preserve every failure and never reselect a subset after observing an outcome.

Note that reused P2/P6 runner metadata labels Arm A as original and Arm B as public for their original two-arm comparators; **in P9 these labels mean path-public and typed-public, not stock original Kani versus the first P1 migration.** The source blobs and full protocol take precedence when interpreting these labels.

## Conclusions permitted

If successful, P9 demonstrates exact selected real Kani+CBMC outcome preservation using typed associated-item names in place of formatted public paths, with no additional Rust compiler API. It supports a smaller task-specific public semantic dependency, not overall Kani independence, compiler soundness, proven API versioning guarantees, an empirical human labor reduction or third-party review. The previous P8 path-public result and earlier failing P6 stock compiler baseline remain distinct evidence records. The project performs all technical checks and acceptance internally.
