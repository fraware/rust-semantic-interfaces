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
