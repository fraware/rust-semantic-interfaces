# Decision log — private research governance

This ledger records project-owner research priorities and machine evidence, not maintainer approval. Historical source and raw failed CI are preserved elsewhere. No release or upstream contribution is authorized.

## 19 December 2026

**D1 — Keep the 23-line retained-constant accessor frozen.** A2/A3 and selected A4 measurement are established, while external demand and avoided repairs are unproven. Do not expand compiler surface on the basis of internal fixture success. Evidence: [strategic roadmap](ROADMAP_2027.md), [upgrade case](UPGRADE_CASE_5344.md).

**D2 — Investigate independently documented trait lookup, Kani #4252, first.** This is a separate consumer task with an existing public-API-only candidate. The question is whether a caller can select the same definition without internal per-item conversions, with all remaining private dependencies counted. Evidence: [source assessment](INDEPENDENT_USE.md) and [P0 experiment](P0_TRAIT_LOOKUP.md).

**D3 — Record a failed typed-name assumption and revised contract.** The typed associated-item name loses the r# raw prefix in the tested case. Public qualified definition names reproduced the original path matcher on the selected fixture. Source-language name presentation, ownership and compatibility are distinct. The correction was informed by observed failures and is not an unseen held-out validation. Evidence: [six-run sequence](P0_TRAIT_LOOKUP.md).

**D4 — No upstream publication or adoption inference.** Two toolchains passed a 70-case fixture each. The provider-side owner and consumer maintainer have supplied no explicit acceptance, so S1, S3, S4 and S5 remain open. Do not turn this private AI-assisted experiment into a public Rust/Kani submission absent applicable human and policy review. Evidence: [human review gate](HUMAN_REVIEW_GATE.md).

**D5 — Actual Kani source integration passes narrow regression gate, no upstream action.** The private two-helper lookup refactor compiles on stock Kani and preserves 18 existing named resolver unit-test outcomes across baseline and migrated arms, with 12 mutation controls. Two earlier linker failures were pre-treatment setup problems. This provides a concrete consumer integration result while retaining other privileged Kani operations and an unresolved printed-definition-name stability contract. Human confirmation and maintenance benefit still have priority over new API surface. [P1 record](P1_KANI_INTEGRATION.md), [passing CI](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50480049093).
