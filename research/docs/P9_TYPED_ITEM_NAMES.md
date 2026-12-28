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


## Executed P9 result — 19 December 2026

**Passed:** [CI run 50504149062](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50504149062), source revision 05dac3ce41b74d86a89552f8b1f49c5ad66f3e42. Each of the two pinned compiler matrix jobs passed 9 typed-source mutation controls, 8 prior P8 source controls, 8 semantic-result controls and 13 real-regression result controls (38 control tests per job). The November job was 155833794420; the proposed December job was 155833794015.

In both compiler profiles, source Arm A was the previously P8-corrected **path-public** Kani lookup at exact blob 764d99b132998c06f736558ddece910cf0ccb02f. The new **typed-public** variant was generated from exactly that blob and produced identical modified source Git blob 10f7c48cf77227015621b5b46f715c6128310910 on both compiler pins. This typed variant uses typed AssocKind names for the selected trait-member lookup, compares against the raw-identifier-normalized requested name, excludes anonymous/synthetic unnamed associated items, and does **not** call DefId::name() for that lookup. The other Kani internals and its independent name-matching function for unrelated paths are unchanged from the repaired baseline.

**All real verifier observations passed:** Each of the four source/clock arms ran 6 P6 adversarial cases (4 actual positive CBMC proofs, 2 deliberately false proofs correctly refuted) and 11 original P2 upstream Kani regressions (10 successful Kani/CBMC proofs and 1 deliberately false assertion correctly refuted). Thus each arm passed 14 positive and 3 negative controls, totaling **68 correlated case/arm observations** across the two compiler profiles: 56 actual successes and 12 intentional failures. Both the semantic and regression comparators agreed exactly on all selected tasks. No regression fixture was altered, removed or chosen after seeing results.

The four resulting Kani compiler executable SHA-256 digests are distinct:
- November path-public: 1e8c95599a9c2bd31812edf24ed213fca708fc4331403b3f557d5a5d86309495.
- November typed-public: ac007044c981fc80077ae0639477f1ac18e58be034c7bb0528ad702f08e12a77.
- December proposal path-public: 6a40eb9fc267d675d3d7cdfae56f1d0eadee7056c092d3b229975a09bd6dfb99.
- December proposal typed-public: eb186bdf18f8bd31dc76e990b833dfe320612358b086d83363acb9fed91a3d61.

GitHub original workflow artifacts at completion:
- November artifact 17315877784, advertised ZIP SHA-256 104d1b6619104a43d6cba2476bd87cbc9b18f0b2f576b56fae24b720bd037678, size 96,151 bytes.
- Proposed December artifact 17316211968, advertised ZIP SHA-256 c361d3315d8aec8be9584732c949bbf7ccc14cee055dfce62afaf9bcefe64281, size 98,091 bytes.

The independent Git-backed archival verification and separate read-only original ZIP replay are additional steps. The source and runtime CI result alone does not establish that independent check.

**Project decision:** The typed-public variant is the **preferred internally tested trait-member lookup contract** over formatted definition path matching for the specified tasks. It exposes no new Rust provider API method and removes a presentation-format dependency from one selected Kani semantic operation. It does not establish all Rust name-resolution cases, cross-session identity, macro hygiene, reviewer acceptance, actual maintenance cost savings, a landed upgrade or scientific novelty. The original P6 failure and post hoc P8 repair histories are preserved unchanged.


## P9 internal evidence acceptance — 19 December 2026

**Internal engineering gate accepted for its specified task family.** The original [P9 four-arm CI 50504149062](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50504149062) passed on both pinned Rust compilers. It compared two distinct public Kani trait-item lookup implementations: a P8-corrected version reading formatted DefId path segments, and a typed version using existing public AssocKind names with consumer-side raw-identifier normalization. Each arm ran six adversarial P6 real proof cases and eleven previously selected upstream Kani P2 regression cases. All 68 correlated case/arm results matched the preregistered expectations: 56 actual successes and twelve deliberately false proofs refuted, not 68 independent trials.

A **separate in-project auditor**, [direct original ZIP audit CI 50505922712](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50505922712), independently retrieved the two original GitHub Actions artifact ZIPs by immutable ID, rehashed the exact ZIP bytes and individually reparsed all 68 Kani/CBMC proof logs, source blobs, compiler binary identities, selected harnesses and deliberate negative outcomes. Its ten adversarial parser controls passed. The first audit attempt had failed on a mismatch in parsing aggregate experiment summary keys; the correction removed reliance on aggregate result field names and independently checked every original individual proof record. Both versions are preserved in private Git history.

The same auditor was then committed to the canonical evidence tree, and [Git-backed original artifact replay CI 50506073877](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50506073877) independently passed the same 68 raw-log observations with ten mutation tests against original ZIPs preserved by the [archive workflow 50504625433](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50504625433). The archive report records **205 original ZIPs, 116 terminal runs, two historically empty failed runs, no pending or unpreserved expired artifacts, integrity passed**. The P9 original ZIPs are November 17315877784 (SHA-256 104d1b6619104a43d6cba2476bd87cbc9b18f0b2f576b56fae24b720bd037678) and proposed December 17316211968 (SHA-256 c361d3315d8aec8be9584732c949bbf7ccc14cee055dfce62afaf9bcefe64281).

**Decision:** Prefer the P9 typed public associated-item name boundary for the selected Kani trait lookup task. It uses no additional Rust provider API, avoids the earlier displayed definition-path dependency in that helper, and preserves tested real proof behavior after a localized consumer-side raw spelling normalization. Source blob 10f7c48cf77227015621b5b46f715c6128310910 was identical on both Rust pins. The other Kani solver/driver and name-resolution responsibilities still use internal compiler operations. This is internal project acceptance of a *narrow engineering result*, not a claim of full Rust identifier resolution, soundness theorem, approved public/semver contract, externally accepted adoption or measured net human repair savings.

**Next decision:** Freeze new synthetic variants and follow the previously registered [first landed Kani toolchain event](NEXT_TRANSITION.md) or an independently sourced genuinely new downstream consumer task. The known Kani #5344 proposed December upgrade has not landed; do not treat it as the prospective first event or infer avoided human labor from the successful compatibility results.
