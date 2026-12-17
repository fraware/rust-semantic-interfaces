# A4/C1 evolution evidence and upstream corpus (17 December 2026)

## Archived E7a reconciliation

[CI run 50063066160](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50063066160), job 154338631034, head d9a120761abf33226bf0c8f88540d4dfffab0e23. Script [evolution/reconcile.py at immutable head](https://github.com/fraware/rust-semantic-interfaces/blob/d9a120761abf33226bf0c8f88540d4dfffab0e23/evolution/reconcile.py). Inputs: original artifact 16725544439 (SHA-256 892daa3c7665563791f204a129c23dcc030fa3d6f48bb65f54683319361c73b3) and 16726756915 (daae35505a6bd440efba12691863beba4fff319a913f9adaa8cb4cbb8e479f11), both bytes/digests and ZIP CRC checked. Match crate and exact recorded root path; check original/profile/migrated classifications, exclusion records and per-root counts. Original archived data, not a new experiment.

| Quantity | November | December |
|---|---:|---:|
| Root identities | 499 | 499 |
| Visits | 1015 | 995 |
| Empty lists | 599 | 579 |
| Intrinsic exclusion visits | 20 | 0 |
| Trivial exclusion visits | 0 | 0 |
| Operands | 1430 | 1430 |
| Demanded | 1380 | 1380 |
| Early matches | 40 | 40 |

All 499 identities matched, no root exclusive to either pin. Exactly 20 roots changed visit count, exactly 20 changed intrinsic count; for every root (delta visits - delta intrinsic) and (delta empty - delta intrinsic) equal zero. Zero roots changed decision or operand count. Native exclusions all empty: std::intrinsics::copy (6), core::intrinsics::copy (10), core::intrinsics::ptr_offset_from_unsigned (1), core::intrinsics::size_of_val (3). These path labels are as recorded, not claimed stable identities across versions. Result artifact 17121049730 (9674 bytes; SHA-256 e795a7e51b673c8666c0732d4da3cb848c42f7a98d0feb7dbaa8aee92d182d91), includes every joined row and residual.

Rust [7d1f0a94](https://github.com/rust-lang/rust/commit/7d1f0a94ee1fc271969430611b1643e7d7236244) is a source-grounded mechanism for this observation; A3 confirms the exact availability shift. This reconciles aggregate counts **at each matched root**. It does not show the full order/identity of all visits or exclude cancelling unrelated changes within a root. No isolated intervention on the upstream commit, causal maintenance savings, or new theorem claimed. An isolating experiment would replay parent and child of 7d1f0a94 with matched client/toolchain and trace each visit; no assumption that nightly builds exist at those hashes.

## A3 intrinsic catalog matching

Direct log comparison, corrected run 50060987131, first configuration of each pin: 211 native must-override intrinsics, 216 December, 207 shared exact printed paths, 4 native-only and 9 December-only (reflection-related). All 178 previously available shared entries became unavailable; all 178 native available lists empty. This is path matching within the enumerated catalog, not formal cross-version identity.

## Bounded upstream maintenance inventory

Window: 2026-09-01 through 2026-11-30 UTC creation time, last three complete calendar months. Endpoint repos/model-checking/kani/actions/workflows/toolchain-upgrade.yml/runs, each month independently paginated, exact count and duplicate checks; auxiliary issue and PR searches on the same creation window. [CI job 154338629990](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50063066160/job/154338629990) passed, 91 scheduled workflow records, 91 sum of latest run_attempt counters, 90 concluded success, 1 cancelled. Raw pages and normalized inventory in artifact 17119713308 (124539 bytes, SHA-256 0126451ac1428b916b9de011890376cca8e79c22bd1cee0031796b87f1adfedc).

Important: the pinned Kani workflow and scripts/toolchain_update.sh use successful workflow exits when an existing issue/branch is found or when a failure issue is created. 90 successful workflows are **not** 90 successful compiler upgrades. Eight matching failure-issue records observed via title search (4847, 4866, 4935, 5009, 5061, 5189, 5200, 5231); issue creation time and targeted nightly differ. This is an auxiliary search, not a denominator or evidence of preventable breakages.

Follow-up [classification revision b76ed821](https://github.com/fraware/rust-semantic-interfaces/commit/b76ed821c0ecadaf7acc1bfb73d207e59757e1dd), [run 50063543066](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50063543066): digest-pinned original inventory, exact upstream head toolchain records, per-run job metadata, available log excerpts with raw log hash/size, explicit unavailable categories. Distinguish linked failure issues, issue/PR step success, skips, cancellation and unresolved actions. Next stage must reconstruct distinct transitions, merge/repair commits and affected extraction sites. Log retention and public API permissions can censor evidence. No claim of complete upgrade classification yet. The broader workflow path trigger also started a redundant metadata/reconciliation run 50063542916; do not treat as new independent evidence.

## Dependency claim

At Kani pin 5cc279ed661517b473331148347c7c8c72523c9e, classifier blob 6ba5c807d586e853891ffd2e1df2332e702c8085, the migration removes exactly one direct `body.required_consts()` read in body_has_generic_const_block and changes its owner argument at one caller. It still uses rustc_internal::internal for definition and generic arguments, internal early binding/substitution, anon-const kind, flags, raw availability, instance_mir and internal GenericCalleeCollector. Conversion is a new dependence, not elimination of rustc_private. The observed upstream event affects availability/worklist traversal that both original and migrated code already handle; it does not demonstrate that this accessor avoids a repair. Count only actually prevented repairs if a relevant transition and counterfactual are established.

## Terminal upstream classification (job 154340291517)

[50063543066](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50063543066) passed at b76ed821c0ecadaf7acc1bfb73d207e59757e1dd. All 91 run records classified at the level of observed workflow actions: 9 pr-step-succeeded, 73 update-succeeded-no-action-unresolved, 8 failure-issue-linked, 1 cancelled. All 45 distinct Kani head toolchain records resolved; 91/91 job logs unavailable through attempted retrieval. Job metadata, recovered pin source, per-run missing-log reasons and exact classification preserved in artifact 17121386769 (82291 bytes, SHA-256 13c5afd31ff31da732f8f7c5d0f54ae5dc89b1c4be4637cf1c3445298de7ec79). A passed classification job means the frozen data was processed, not that every outcome or repair is known. No upgrade success rate from 90 CI successes, no missing logs imputed. Redundant 50063542916 passed (artifacts 17121791277/17120418772); retain it as redundant refresh rather than independent replication.

## Independent landed toolchain-commit screen — negative maintenance result

Read-only GitHub REST commits listing at immutable upstream Kani main head 6eb6985c5ffe44593367a9c84bc0f02882b90b31, path rust-toolchain.toml, since 2026-09-01T00:00:00Z, until 2026-11-30T23:59:59Z, per_page=100. Returned 17 entries; retrieved all 17 exact commit details and file lists. Window is commit listing time, not target nightly date, and these are landed file-change commits, not all upgrade attempts or all preparatory repairs. 8 pin-file-only commits, 9 with additional files. One touched the exact target classifier file kani-compiler/src/kani_middle/codegen_units.rs. Its complete patch changes args_mention_const_param parameter type from ty::GenericArgsRef<'_> to ty::GenericArgs<'_>; it does not change the required-constant extraction. This dependency is still present in the migrated classifier design (raw generic arguments), so do not count as a prevented repair. No direct required_consts extraction change identified in any of these 17 listed commits; this is a negative observation in a bounded commit screen, not proof that no historical break occurred, and not a causal counterfactual. Prior versions may predate the extraction helper. Additional repair/preparatory commits and PR links must be inspected before any maintenance savings estimate.

| Kani commit | Nightly transition | Changed files | Other than pin |
|---|---|---:|---:|
| [18a8d803](https://github.com/model-checking/kani/commit/18a8d8031edfe47f3ef3d3aceea8ee40b8843f6d) | Nov 22→23 | 1 | 0 |
| [bd74dd6f](https://github.com/model-checking/kani/commit/bd74dd6fa59abb71282564009c3fac8e7d5caea3) | Nov 21→22 | 1 | 0 |
| [87c87010](https://github.com/model-checking/kani/commit/87c87010eda7797d7fa14033ca68bcbe17184a63) | Nov 20→21 | 1 | 0 |
| [b62331c9](https://github.com/model-checking/kani/commit/b62331c9d7c2acc78559f2d2fbfa11b95e4a0fcc) | Nov 19→20 | 16 | 15 |
| [62e6f800](https://github.com/model-checking/kani/commit/62e6f800a2138bdc85ce57a379e7007583803a91) | Nov 18→19 | 4 | 3 |
| [969f4648](https://github.com/model-checking/kani/commit/969f4648980a8e66cd0ca32fd3e714a55ac32cef) | Nov 12→18 | 31 | 30 |
| [faffcee3](https://github.com/model-checking/kani/commit/faffcee3bca2770c03bd21c3bde89cc8f6f7a14e) | Nov 11→12 | 1 | 0 |
| [a3c8b861](https://github.com/model-checking/kani/commit/a3c8b8610739aab7d2c864bd4021086a5e7c0d94) | Oct 23→Nov 11 | 62 | 61 |
| [72e1f2a7](https://github.com/model-checking/kani/commit/72e1f2a7f707002271fec0790334d2c9f2d44429) | Oct 22→23 | 1 | 0 |
| [cd355b0b](https://github.com/model-checking/kani/commit/cd355b0bccd32300713bc2ce4f765dafa1510607) | Oct 21→22 | 1 | 0 |
| [e6c34ef2](https://github.com/model-checking/kani/commit/e6c34ef287f5e19c1be7b463ed2f100adbf5fbe4) | Oct 12→21 | 10 | 9 |
| [9461e07a](https://github.com/model-checking/kani/commit/9461e07af7ec929f050aa4192f29363c9be07779) | Oct 11→12 | 1 | 0 |
| [08c1e7ca](https://github.com/model-checking/kani/commit/08c1e7ca1bf9b3d988a7a2fe2b0a2034609a5d0f) | Sep 25→Oct 11 | 32 | 31 |
| [fb8c50ea](https://github.com/model-checking/kani/commit/fb8c50ea4e84d8b1bf566d605e4e5ce9e69d73a2) | Sep 24→25 | 1 | 0 |
| [c35cb962](https://github.com/model-checking/kani/commit/c35cb962263e954554f3476ebe58dc5fc375fb78) | Sep 23→24 | 2 | 1 |
| [de756c93](https://github.com/model-checking/kani/commit/de756c93615670fee1bcd34efba02c672ab2dcce) | Sep 22→23 | 3 | 2 |
| [b35a4464](https://github.com/model-checking/kani/commit/b35a4464cdecd97ec535b15ce839a2bc5ce0916a) | Aug 21→Sep 22 | 32 | 31 |

Do not infer maintenance effort from file counts; mixed changes may be unrelated to pin migration. This screen does not establish a benefit for the narrow accessor. A4 remains open.

## Classifier-file history — explicit downstream need and retained dependencies

At immutable Kani main head 6eb6985c5ffe44593367a9c84bc0f02882b90b31, same UTC commit-listing window Sep 1–Nov 30, queried commits by path kani-compiler/src/kani_middle/codegen_units.rs (per_page=100). 13 returned commits; fetched each exact commit and inspected target-file patch for changed extraction, provider, availability, substitution or parameter types. This supplements the 17 pin-file commit screen; no claim that path history captures all upstream dependencies or preparatory changes.

| Commit | Subject / relation to target |
|---|---|
| [783e7f7d](https://github.com/model-checking/kani/commit/783e7f7d1995103b9b0e3f1cb9c2a24be81f750b) | Sep 22 #4820 introduces the const-block classifier and direct required_consts read; explicit source comment identifies lack of rustc_public observation. PR links std autoharness failure #4794 and verify-rust-std #687. Direct evidence of missing observation at introduction, not independent endorsement of our API. |
| [3e07bd2d](https://github.com/model-checking/kani/commit/3e07bd2de6a8e143d3a577014a8941b0425486e8) | Formatting trait support; no targeted changed line. |
| [ce4f94c2](https://github.com/model-checking/kani/commit/ce4f94c2a90f7e6a447d30f4596f8a2bd828dbe1) | Sep 30 #4848 repairs optimized_mir selection via instance_mir and adds comptime skip. Direct relevant repair, but our migration still calls instance_mir for traversal; do not count as avoided. |
| [e8e1e1f5](https://github.com/model-checking/kani/commit/e8e1e1f5c4f98ce665177f5794aa93ce0015fab8) | Variadic ABI skip; no targeted changed line. |
| [c8464039](https://github.com/model-checking/kani/commit/c8464039a771d6b0a6553492379dfc073074c520) | Generic instantiation unit type; no targeted changed line. |
| [5193da65](https://github.com/model-checking/kani/commit/5193da65e5987bb66edeb7593f8eb8566fc323fc) | SIMD scalar unsupported; no targeted changed line. |
| [1640445d](https://github.com/model-checking/kani/commit/1640445da3fa0d2cb19739652057dc992fef3f18) | SIMD float mask handling; no targeted changed line. |
| [1d997018](https://github.com/model-checking/kani/commit/1d997018a45f1ed7bc654fc6995e1a0160094218) | Bounded MultiCharEq arguments; no targeted changed line. |
| [7f89576f](https://github.com/model-checking/kani/commit/7f89576f810972d79eadc818635e98e8b5386d13) | Tail calls unsupported; no targeted changed line. |
| [a3c8b861](https://github.com/model-checking/kani/commit/a3c8b8610739aab7d2c864bd4021086a5e7c0d94) | Nov 16 #5157 GenericArgsRef -> GenericArgs; retained dependence. |
| [f12e0f3b](https://github.com/model-checking/kani/commit/f12e0f3b1f14c6aac79ffd7846d107715b9062b1) | Nov 18 #4981 extends classifier to type-dependent guards, argument substitution and worklist; retained client analysis responsibility. Direct extraction remains unchanged. |
| [c242c1ea](https://github.com/model-checking/kani/commit/c242c1eafc3f13be9980d7eefab53737528b06c0) | Bounded Rc/Arc reporting; no targeted changed line. |
| [1ec4892d](https://github.com/model-checking/kani/commit/1ec4892d4da0e841cea8329856d04aad3e54a977) | Panic contract clauses; no targeted changed line. |

Conclusion: explicit unmet observation demand is evidenced by upstream code, but this is distinct from observed avoided repairs. No direct extraction break or repair identified after introduction in the bounded classifier-file commit screen. The relevant provider fix and generic-argument change both affect retained dependencies. A more expansive interface would need a separate demonstrated downstream requirement and validation; no automatic API scope increase. User/maintainer decision: consider this as a narrow extraction abstraction, not a proven maintenance optimization. Continue only on demonstrated value, policy eligibility and reviewer feedback.
