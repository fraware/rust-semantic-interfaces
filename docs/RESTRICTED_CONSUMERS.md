# C1 — Restricted public consumers and prospective evolution gate

## Historical local predicate: executable alternative to direct internals

PR [#31](https://github.com/fraware/rust-semantic-interfaces/pull/31), head 53390d25599b46106c50e5ec2a2ddbd71277a7bc, [run 50119709243](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50119709243) passed both pins. Existing public Visitor/Visitable (blob acc3334769613779c079b895343fef3e491c44ae at both compiler pins) permits structural parameter inspection. The historical Kani has_param tests HAS_PARAM, including HAS_RE_PARAM (early-bound region), HAS_TY_PARAM and HAS_CT_PARAM inside outer const arguments; source flags blob 4c6ed9d44e059018cb77556bba8b70f3b8fbadea and visit.rs blob 396c8c17a29520c3e93454da3f277da13b1a0924 on native pin. The separately compiled library declares rustc_private for linkage, but uses only typed rustc_public values/visitor, no direct internal semantic queries or imports. The harness and traversal remain privileged. This is a source restriction, not a sandbox or proof of compiler linkage independence. Pattern types are unknown because the public visitor omits pattern contents; traversal work is bounded per const, not a formal recursion or totality guarantee. Explicit Unknown/Unavailable, conservatively true in historical worklist experiment.

| Corpus | November local visits | December local visits | Positive historical local each pin | Roots each pin |
|---|---:|---:|---:|---:|
| fixture | 6 | 6 | 2 | 6 |
| arrayvec | 265 | 259 | 3 | 160 |
| smallvec | 428 | 414 | 0 | 113 |
| num_traits | 322 | 322 | 0 | 226 |
| total | 1021 | 1001 | 5 | 505 |

All 2022 observed local decisions known and exact, zero unavailable/unknown; 1010 historical root comparisons with the restricted local predicate matched. No claim beyond sampled contexts. This shows the actual raw const-param test need not use internal access on these workloads; the earlier graph counted a particular implementation, not a necessary privilege. No new provider API.

Artifacts: native 17147301155 SHA-256 5a28c8004df6648a62d80c729d5a5894e295c96329b101495c24324bd194177d (59865 bytes); December 17146327504 SHA-256 04669db2f0e648792f609c04173eb9d0011d09c549e8bc47455fbb9faaf58bed (59584 bytes).

## Current local predicate: public structural flag computation

PR [#32](https://github.com/fraware/rust-semantic-interfaces/pull/32), head a58eaa42f34ecfd0b7043a14d03c3ce55f6cae58, [run 50120318285](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50120318285) passed both pins. New restricted library computes presence of type/const parameters after simultaneous substitution using public visitor and indexed public GenericArgs; visits replacement without recursively substituting it. It does not construct substituted types, normalize or claim general equivalence to EarlyBinder. Work and depth bounds, pattern types and invalid indices/kinds yield unknown. Public generic context is supplied by privileged test driver. For each observed unevaluated operand compare exact flags to internal substitution+TypeFlags reference; for each local context compare with and without explicit per-operand inline-kind facts from internal reference. Unknown is separate from false. No actual provider API exposing those facts implemented; oracle is an explicitly privileged side input, not independent evidence for that fact.

| Corpus | Unevaluated operands each pin | Unknown without inline-kind each pin | Unknown reference false/true each pin |
|---|---:|---:|---:|
| fixture | 5 | 1 | 0/1 |
| arrayvec | 331 | 37 | 37/0 |
| smallvec | 770 | 186 | 185/1 |
| num_traits | 237 | 0 | 0/0 |
| total | 1343 | 224 | 222/2 |

All 2686 flag comparisons exact, zero unknown flags. Without inline-kind 1574 definite local answers exact, 448 unknown across 2022 visits (77.8437% definite coverage); no incorrect definite answers. With kind side input all 2022 local answers exact/known. For each pin 222 of 224 unknown reference false, 2 reference true; conservatively treating unknown as true would change those 222 local negatives, not necessarily 222 roots or harness decisions. No root-level migration of current restricted classifier evaluated. Earlier historical root tests rerun. Coverage is implementation-specific; no impossibility of alternative public derivation, no proof of necessary extra API, no extrapolation to arbitrary MIR or all type forms. This is a stronger executable baseline than the earlier graph.

Artifacts native 17145734147 SHA-256 3cfeb965b3efd7b27d733f2fead5c8cfa131890b653f5d681d869d0dd0af6b84 (62023 bytes); December 17147657890 SHA-256 9a2a880d6a7ac4743450a27fb7efbd35bb022e7e6cac4c5e53837ba4fb5afd83 (61775 bytes). Artifact metadata digests; archive verification separately tracked.

## Placement sensitivity

The original eight-node graph is an implementation-specific baseline, not a lower bound. New variant removes privileged label on historical raw parameter test; third variant replaces instantiation+flags with direct public structural flag computation (only the tested task-relevant operation, not general substitution). Privileged local operations then extraction and inline-kind in that declared graph. The strict feasible-placement conclusion must be recomputed, because the consumer can use its own context. [Sensitivity implementation](https://github.com/fraware/rust-semantic-interfaces/tree/b6dbb14bff8985962ce9be1b58621359b6583b4a/responsibility-model), run 50120750412 executing at checkpoint. Model conditional on graph semantics, no API optimum or general sufficiency.

## Prospective evolution protocol — frozen before any new event is selected

Date 17 December 2026. Source-screen cutoff: observed model-checking/kani main head 6eb6985c5ffe44593367a9c84bc0f02882b90b31. Direct path history for kani-compiler/src/kani_middle/codegen_units.rs since 2026-11-23 returned no new commits at that head; issue search for autoharness/const after that date returned #5238 concerning loop-contract feature flags, not this classifier. No genuinely new qualifying consumer change identified. Retrospective work above is calibration, never counted as prospective evidence.

Freeze existing candidate patch and typed visitor implementation identities at #31/#32. Compare (A) original internal reference, (B) retained operand access + restricted public local operations (explicit current privileged driver/traversal, no undisclosed extra local internal capabilities), (C) same plus declared inline-kind side facts, conditional oracle only until implemented by a real provider, (D) historical task Boolean baseline (known inadequate for new task). The latter two are not claimed independent deployable architectures; a full provider implementation and dependency boundary must be specified before comparative actual repair claims. Do not select or expand interfaces after seeing held-out outcomes and call them frozen.

Selection: first three chronological merged commits strictly after cutoff head on Kani main changing the local generic-precondition predicate, traversal, missing-data policy or relevant semantic dependencies; use git ancestry and actual diffs, not title alone. Record all screened path-history commits and exclusions, dates, source hashes and independent issue/PR reference, including irrelevant/negative changes. If no qualifying events, report none and retain gate. For each event, use exact pre/post Kani commits and provider pin(s); if dependency changes require unsupported migration, classify blocked and retain. Compare task-relative reference outcomes on same frozen corpus plus newly added upstream regression controls (new cases kept separate); retain exact known mismatches, unknown/unavailable and worklist decisions. Provider-only change fixes client code and admits contract-consistent provider changes; consumer-only change fixes provider and interface, changes only client logic within permitted access. Joint changes reported separately. Explicitly record provider source edits, consumer source edits, added privileged imports/queries, failed builds, blocked cases, commands and complete logs; diff/LOC are structural proxies, actual developer effort needs independent human timed work. No invented labor estimates. Report runtime only under new matched protocol with approved budget. No claiming no change based on limited search. Do not merge or publish. If no substantive comparison beyond modularity/evolvability baselines, classify as engineering study. C1 novelty and C2 gate open. A4 incomplete; A5 and B1 human decisions open.

## Terminal placement sensitivity result

[50120750412](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50120750412), head b6dbb14bff8985962ce9be1b58621359b6583b4a, completed success. Four original model tests passed. Three graph variants enumerated, no change to original baseline:

| Graph | Assignments | Feasible | Nondominated | Strict feasible | Strict omitting context request | Candidate privileged local nodes |
|---|---:|---:|---:|---:|---:|---:|
| Original | 256 | 23 | 12 | 1 | 0 | 4 |
| Public raw visitor | 256 | 23 | 6 | 2 | 0 | 3 |
| Public structural flags | 128 | 17 | 3 | 4 | 2 | 1 |

The third variant replaces instantiation+flags with task-specific structural flag calculation, not general substitution. A strict feasible placement exports unevaluated operand representation and inline-kind, requests only owner, and leaves both reductions and flag computations client-side. Conditional on the fixed graph and modeled operations; actual client still receives context via privileged driver, actual inline-kind is oracle input, no full traversal migration. The old conclusion that strict placement must request context was graph-dependent; do not generalize to all architectures. Artifact 17148141199 (734 bytes, SHA-256 0cf5a843b195735f8d29bcb6d03aceb99a6cc31862097ad14cbf9208dcab874e). No API change; no measured repair/maintenance or runtime costs. Prospective gate remains open.

19 December checkpoint: [inline-constant experiment](INLINE_CONST_SEMANTICS.md). A full original-Kani-worklist comparison on both compiler pins found 103 additional conservative positive root classifications out of 499 real roots when inline-kind facts were withheld; privileged-kind arm exactly matched all 505 roots per pin. Separately, a **private typed ConstDef::is_inline_const_block prototype** reproduced 1,010 root classifications and 2,022 current local decisions across both pins, using the restricted typed consumer (driver/worklist still privileged). All original successful ZIPs were digest-verified and replayed in CI 50464011554; three pre-experiment infrastructure failures preserved. The original 23-line candidate source blob is unchanged. This is not an upstream proposal, independent review, whole Kani proof or accepted overhead result. See PRs #33/#34.
