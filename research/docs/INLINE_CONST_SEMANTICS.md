# Inline-constant semantics — complete downstream consequence and private experiment

Evidence checkpoint: 19 December 2026. **Experimental, private, not an upstream API proposal.** The original 23-line `DefId::required_consts` candidate remains unchanged: Git blob `cf968ad01c8026eab4bdb6d8e7b82b251cb42f99` matches on reference and experimental branches.

## Existing public information

Both pinned Rust revisions (native `137d1d49458b73b7b85d2c1599d8730886d65e47`, December `a27f10be2667d9e20097e243fd5e9c25c6b5c7fe`) contain these identical public source blobs: `crate_def.rs` `6f641b2a28753397e4f5b61fcf5e4ea6ba2bb09c`; `ty/def.rs` `2ce9c1d572c5333ac914083668ecd9876a342aa3`; `ty/tys.rs` `6a41392d1c3e4287f19b794012664d2eaa54c3fd`; `lib.rs` `ac2d1eb7a7a429ccaff15df7da95464b494aba1b`.

Inspected types: `DefId` exposes name/parent/span, `ConstDef` implements `CrateDef`/`CrateDefType`, `UnevaluatedConst` holds definition, arguments and promotion, and the exposed `ItemKind` distinguishes Fn/Static/Const/Ctor. No typed `AnonConstKind::NonTypeSystemInline` discriminator was found on these inspected public types. This is a bounded source audit, **not an impossibility result** for every alternative publicly supported computation. Names, debugging strings and parsing source spans are not accepted as equivalent typed semantic contracts.

## Full existing-Kani classifier, same worklist

[Draft private PR #33](https://github.com/fraware/rust-semantic-interfaces/pull/33), revision `191d671628ad8f7fb4acc82a067844c2adde7b6c`, [successful CI 50463454036](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50463454036). Both exact pins passed. Same Kani worklist, MIR-provider routing, budget and roots; replace only current local predicate with the separately compiled restricted public structural algorithm. Variant A obtains inline-kind facts from original internal oracle; variant B withholds kind and conservatively treats Unknown/Unavailable as a possible precondition. At each visited step, every definite local answer agrees with the original. Variant A yields exactly the original 505 root decisions per pin. Variant B never loses a positive original root.

| Corpus / pin | Roots | Original positive roots | Additional conservative positives lacking inline-kind | No-kind visits (Nov/Dec) | Reference-kind visits (Nov/Dec) |
|---|---:|---:|---:|---:|---:|
| Fixture | 6 | 4 | 0 | 6/6 | 6/6 |
| Arrayvec | 160 | 54 | 21 | 232/232 | 265/259 |
| Smallvec | 113 | 1 | 82 | 176/176 | 428/414 |
| Num-traits | 226 | 0 | 0 | 322/322 | 322/322 |
| **Real roots** | **499** | **55** | **103** | **730/730** | **1015/995** |

Thus 103/499 (=20.64%) of the purposively selected real roots become **additional positive precondition classifications** if this restricted consumer fails closed on missing kind facts. This is not 103 executed harness skips, 103 software defects, 103 independent samples or a measured performance/maintenance cost. The no-kind traversal terminates earlier on unknown outcomes: reached unknown/unavailable calls per pin were fixture 1, Arrayvec 32, Smallvec 83, Num-traits 0. Earlier full-current traversal reported 224 unknown local contexts per pin, a different comparison unit. Root identity, additional-positive identity and counts agree across pins.

An initial [run 50463301448](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50463301448) failed before compilation because the shell command was folded into the unittest invocation. The corrected run passed all five checker negative controls and both compilers. Raw success ZIPs: native artifact 17300065790, SHA256 `38d635b0a66afddd22c6ceeca4209d69dab2cce8fcf21dbab1a475827088e1a0`; December artifact 17299532912, SHA256 `b397faf4ebba1594c19218f76b85ff36077bc41bd03fdab53a202386d37fef4f`. Preserve the two setup-only failed-run ZIPs.

## Experimental typed fact: independent additional interface

[Draft private PR #34](https://github.com/fraware/rust-semantic-interfaces/pull/34), revision `6e905e401d30ca1044e2f98aa8d1a31ebe8db5a1`, [successful CI 50463842847](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50463842847). Separately prototype `ConstDef::is_inline_const_block() -> bool` in the pinned `rustc_public/src/ty/def.rs`, with bridge check `def_kind == AnonConst && anon_const_kind == NonTypeSystemInline`. The two Rust sources are modified **only in the disposable experiment**, after applying the unchanged original candidate patch; the full combined diff and pinned source are archived. The restricted library obtains this fact from typed public `UnevaluatedConst::def`, and does not receive privileged inline-kind oracle values. The test driver still supplies generic context and executes Kani's internal worklist.

Result: **zero mismatches across 505 root decisions and 1021 reached local decisions on November; zero across 505 roots and 1001 locals on December.** Per pin positive roots: fixture 4, Arrayvec 54, Smallvec 1, Num-traits 0. No unknown answer is accepted in this arm. This is neither a complete public-only Kani migration nor a formal compiler proof or CBMC run. The additional API adds its own semantic/versioning obligations; no adoption interest or overhead budget has been established. Source-only alternatives to this exact interface require independent evaluation.

Two initial [CI runs 50463671137](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50463671137) and [50463808692](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50463808692) failed in prerequisite source-hash validation, first comparing a candidate-modified working file against pristine source, then passing binary input in Python text subprocess mode. Corrections compare pristine Git objects independently and hash raw bytes. Neither initial failure ran a semantic experiment; all failed-run artifacts are retained. Successful original ZIPs: native 17299769398, SHA256 `e5c485ec54a33a1212caf7fcbb96bbe77fcaf61d85cb09f20660718b133b8d50`; December 17300405422, SHA256 `07c11dcf856e6fe011ba32945e77edde6fb37623b22f2e708786ae8224952295`.

## Independent archived-evidence replay

[50464011554](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50464011554), head `dcaaf2420f80aff52d7e7ebbd2aabdc17bf8ab97`, passed. The trusted replay fetched the two original successful ZIPs by immutable ID; verified SHA256, ZIP integrity, exact revision and compiler pins; reran source-controlled raw worklist and public-kind acceptance checkers; verified all 505 root identities per pin, local visit counts, extra conservative classifications and cross-pin positive root identities. No archive member was executed as code. Result ZIP 17299559734, SHA256 `4b106edaaa618014d236ddea540a3e811bd8d2193c4b0864ff101d1c420767ad`, 1962 bytes. Replay is evidence integrity, **not fresh or independent compiler execution**.

## Decision and next gate

The typed structural visitor and retained operands already support the tested historical predicate. A single additional compiler-owned inline-kind distinction sufficed experimentally for the *current local predicate and complete root classifier* with consumer-owned context and policy. The original candidate is still frozen; the additional method is a separate **alternative for human consideration**, not the default public proposal. Full toolchain independence, current Kani's other internal traversal/dispatch dependencies, general substitution/normalization, API stability, machine-verified code, broader coverage, performance and actual maintenance benefit are open. Under Rust's contribution policy, independent human review and eligibility/reviewer engagement must precede any public submission. C1 prospective future client evolution and scientific novelty also remain unestablished.

## Fresh-checkout archive and source audit — 19 December 2026

[Run 50464411010](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50464411010), head `8bfd6ff855a41c1ee972698962232d686690befe`, completed successfully. Independent hosted checkout ran the existing offline archive, source, observation and later-gate checkers. All 159 listed artifact ZIPs (91 terminal historical runs, one explicitly empty failed-run record) passed advertised digest and ZIP integrity validation, zero expired or pending entries. The source audit verified 122 original source blobs and modes and 98 relative document links. The original source candidate blob was `cf968ad01c8026eab4bdb6d8e7b82b251cb42f99`. The specific new experiment, failed-run and replay artifact IDs were present and archived; the correction histories remained intact. The observation and later A1–A3 gate checks passed. Result artifact 17299813671, SHA-256 `eefd74144d0bd5559445b63a1e701f9d8fa92bb4f54fced94f28c3cb5144a45d` (2,351 bytes). The audit validates archived records and unchanged source identity; it is not fresh compiler execution or independent human review.

The audit is terminal and added to the historical inventory for the subsequent refresh. The previously checked 91-run archive snapshot must not be relabeled as if it included its own audit artifact.
