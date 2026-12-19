# Decision log — private research governance

This ledger records project-owner research priorities and machine evidence, not maintainer approval. Historical source and raw failed CI are preserved elsewhere. No release or upstream contribution is authorized.

## 19 December 2026

**D1 — Keep the 23-line retained-constant accessor frozen.** A2/A3 and selected A4 measurement are established, while external demand and avoided repairs are unproven. Do not expand compiler surface on the basis of internal fixture success. Evidence: [strategic roadmap](ROADMAP_2027.md), [upgrade case](UPGRADE_CASE_5344.md).

**D2 — Investigate independently documented trait lookup, Kani #4252, first.** This is a separate consumer task with an existing public-API-only candidate. The question is whether a caller can select the same definition without internal per-item conversions, with all remaining private dependencies counted. Evidence: [source assessment](INDEPENDENT_USE.md) and [P0 experiment](P0_TRAIT_LOOKUP.md).

**D3 — Record a failed typed-name assumption and revised contract.** The typed associated-item name loses the r# raw prefix in the tested case. Public qualified definition names reproduced the original path matcher on the selected fixture. Source-language name presentation, ownership and compatibility are distinct. The correction was informed by observed failures and is not an unseen held-out validation. Evidence: [six-run sequence](P0_TRAIT_LOOKUP.md).

**D4 — No upstream publication or adoption inference.** Two toolchains passed a 70-case fixture each. The provider-side owner and consumer maintainer have supplied no explicit acceptance, so S1, S3, S4 and S5 remain open. Do not turn this private AI-assisted experiment into a public Rust/Kani submission absent applicable human and policy review. Evidence: [human review gate](HUMAN_REVIEW_GATE.md).

**D5 — Actual Kani source integration passes narrow regression gate, no upstream action.** The private two-helper lookup refactor compiles on stock Kani and preserves 18 existing named resolver unit-test outcomes across baseline and migrated arms, with 12 mutation controls. Two earlier linker failures were pre-treatment setup problems. This provides a concrete consumer integration result while retaining other privileged Kani operations and an unresolved printed-definition-name stability contract. Human confirmation and maintenance benefit still have priority over new API surface. [P1 record](P1_KANI_INTEGRATION.md), [passing CI](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50480049093).


**D6 — Accept narrow real-verifier preservation as demonstrated; do not infer general autonomy.** Ten selected upstream Kani/CBMC harnesses and one deliberately failed assertion yielded identical expected results in original and two-site public-lookup Kani on the November compiler (P2). The same frozen corpus passed on proposed December Kani #5344 (P4), for 44 repeated source/task-arm outcome records across two versions and two code variants. These are correlated, selected tests. The initial substring harness-filter failure and upstream --exact correction are preserved. [P2](P2_KANI_E2E.md); [P4](P4_KANI_E2E_PROPOSAL.md).

**D7 — Proposed compiler evolution is compatible, but maintenance causation is open.** P3's four-arm matrix matched 18 existing unit-test identities/statuses per arm; P4 covers the real verifier. The upgrade remains an unmerged proposal and was previously inspected, so these are observational comparisons. Zero new Rust provider API surface and no documented avoided direct extraction repairs in #5344. Do not select this proposed transition as the prospectively frozen first landed event. [P3](P3_KANI_PROPOSED_UPGRADE.md); [first-landed protocol](NEXT_TRANSITION.md).

**D8 — Shift execution to independent semantic acceptance.** The next discriminating result is Kani owner validation of exact intended trait-name semantics and the usefulness of migrating the two real call sites, alongside rustc_public owner judgment about DefId::name() formatting and session guarantees. The current source was AI-assisted privately; no public submission or generated reviewer message is authorized. If existing APIs suffice but no owner values the integration, stop expanding it. [Human review packet](TRAIT_LOOKUP_REVIEW_PACKET.md); [approval gate](HUMAN_REVIEW_GATE.md).
