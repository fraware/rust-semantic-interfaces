# C1 — Historical traversal, context dependence and responsibility placement

## Exact historical classifier transplant

PR [#29](https://github.com/fraware/rust-semantic-interfaces/pull/29) reconstructs the full pre-#4981 classifier (Kani parent 4e2cdd9d95282681472f72dd884f6a174cd21f76, classifier blob 9edc987da54521773ed371824d06e189cb4cceea), after #4848 provider repair and #5157 alias adaptation. The current reference remains Kani 5cc279ed661517b473331148347c7c8c72523c9e. Exact extraction, two pin-specific December TyKind adaptations, original search bounds and provider dispatch. Hybrid A uses old DefId traversal with new local predicate at identity arguments; hybrid B uses new contextual traversal with old local predicate. These are counterfactual implementations, not upstream historical releases.

Initial run 50114723922 at df074148a10c36b960f738dd6d888f51890c9312 failed both builds: Rust 2021 let chains disallowed, CrateDef trait absent from old worklist module. Correction 6ef2aace8fabcff9cf5bb762cb557af30d824cbe uses edition 2024 and imports CrateDef only. [50114956128](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50114956128) passed both pins and designed controls. Both old and new respective internal and candidate-extraction classifiers agree at all 505 roots per pin.

| Corpus (each pin) | Roots | Old | Hybrid A | Hybrid B | New |
|---|---:|---:|---:|---:|---:|
| arrayvec | 160 | 3 | 17 | 3 | 54 |
| smallvec | 113 | 0 | 1 | 0 | 1 |
| num_traits | 226 | 0 | 0 | 0 | 0 |
| real total | 499 | 3 | 18 | 3 | 55 |
| fixture | 6 | 2 | 4 | 2 | 4 |

Identical patterns both pins: 444 real roots all false, 3 all true, 15 old false/A true/B false/new true, 37 old false/A false/B false/new true. No reverse change. Thus 37 of 52 additional positive root classifications occur only under combined new algorithm within tested hybrids. The hybrid identity-context restriction and traversal changes prevent isolated causal identification of substitution. This is transplanted classifier source on modern compilers, not full historical Kani or actual historical verification decisions. Prior 52 positive local visits and current 52 root changes are distinct estimands.

## Context dependence

PR [#30](https://github.com/fraware/rust-semantic-interfaces/pull/30), 38da4b3041851ffa9177340e5887cf3a5194038a, [50115451017](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50115451017) passed both pins. Group actual current visits by exact rustc-internal DefId within session; do not identify numeric handles across sessions. Every local reference and candidate projection asserted.

| Corpus | November owners/visits | December owners/visits | Mixed groups per pin | Minimum owner-only errors per pin |
|---|---:|---:|---:|---:|
| arrayvec | 173/265 | 172/259 | 5 | 7 |
| smallvec | 133/428 | 130/414 | 0 | 0 |
| num_traits | 230/322 | 230/322 | 0 | 0 |
| fixture | 6/6 | 6/6 | 0 | 0 |

Mixed arrayvec groups both pins: as_slice 1 false/23 true, as_mut_slice 1/8, try_push 2/2, push_unchecked 3/1, truncate 2/3. First witnesses [Self/#0] false versus [arrayvec::ArrayVec<T/#0, CAP/#1>] true. Seven is minimum error over observed visit multiplicities; not population rate. Separate direct control queries same type_guard<T> at identity [T/#0] and concrete [u64]; distinct args, unchanged retained list, reference and candidate true versus false. Concrete direct context is not natural traversal visit. Refutes a deterministic Boolean per owner on observed contexts; does not refute contextual endpoint or reusable descriptor/function. Does not establish necessity of full retained operand representation.

## Research formulation

For provider version v and consumer task w define producer states D_v, client contexts C_v and reference outcome Q_(v,w): D_v x C_v -> A_w union {unavailable}. Task includes transitions, search bound and missing-data behavior as applicable. Exported operations have typed input/output, version-relative availability, semantic preconditions, dependencies and authorized executing principal. Freeze interface S and admissible client language L(S,K), with explicit side capability set K, before evaluating a new task. Exclude arbitrary owner-identity lookup, debug parsing and unlisted privileged operations. Current experiments use internal side operations, so no public-only client feasibility follows.

A design implements exact reference outcome on declared coverage domain; undefined/unsupported states separately accounted for. Provider-only change v->v': keep client program fixed, allow producer adaptation consistent with contract, compare Q_(v',w), not old answer where semantics intentionally change. Client-only change w->w': freeze producer interface and implementation at v, ask whether admissible new client program exists and measure actual adaptation. Context and identity transport must be explicit, not reuse session handles. Quantify over declared changes, not arbitrary future programs. Joint changes have separate obligations.

Vector costs: producer implementation/repair effort; client privileged dependencies and repair effort; blocked changes; coverage and correctness failures; runtime/resources; context and semantic observations crossing boundary; authority/assurance assumptions. Structural proxies are not labor or money. No scalar weights without evidence. Context dependence is a hard feasibility constraint. Existing traces alone do not identify optimal placement.

## Bounded executable placement model

[50116169267](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50116169267), commit fc089a8f72cd6a57dfcebdc76a31693dad25a738, branch review/c1-responsibility-model, four unit tests passed. Eight-node local DAG: retained extraction, unevaluated inspection, old raw const-parameter test, contextual instantiation, inline-kind query, substituted flags, old reduction, new reduction. Inputs owner/context from client; five nodes privileged, two reducers policy. One-round producer closure: dependencies only request inputs and producer nodes. Both results delivered to client. Exact abstract operations assumed; exclude alternative encodings, caching, multiround, source transformation, full worklist, availability policy, ABI/session bootstrap. 256 assignments enumerated, 23 feasible, 12 nondominated under five structural metrics.

| Placement | Producer nodes | Privileged client nodes | Producer policy nodes | Exported values | Request values |
|---|---:|---:|---:|---:|---:|
| all client/internal | 0 | 5 | 0 | 0 | 0 |
| candidate extraction-only | 1 | 4 | 0 | 1 | 1 |
| contextual decisions on producer | 8 | 0 | 2 | 2 | 2 |
| producer primitives/client policy | 6 | 0 | 0 | 3 | 2 |

Within this graph, strict zero privileged client nodes and both reducers client-controlled permits one assignment, exporting raw_const_param, inline_kind, sub_flags and requesting owner/context. No strict assignment omitting context. By graph construction; no optimal Rust API, public method count, bytes, runtime, measured actual dependency count or all possible encodings claim. All-client has no crossing of modeled new interface, not zero real coupling. No API change.

## Prior art and decision

Parnas (1972), [On the Criteria To Be Used in Decomposing Systems into Modules](https://doi.org/10.1145/361598.361623); Sullivan, Griswold, Cai, Hallen (2001), [The Structure and Value of Modularity in Software Design](https://doi.org/10.1145/383845.383858); Cai and Sullivan (2012), [A Formal Model for Automated Software Modularity and Evolvability Analysis](https://doi.org/10.1145/2377656.2377658). Established baselines for hiding decisions, options value and automated changeability analysis. Abstract interpretation completeness, query determinacy, multistage optimization remain relevant. Bibliographic/abstract screening, not systematic full-text review. Enumeration is standard, not new algorithm/theorem. Testable question: with frozen client language and explicit producer-only operations, do particular placements support more held-out real client task changes while controlling actual repair effort and preserving version-relative decisions? Need additional independently documented changes, paired actual implementations, common oracle, prospective holdout, reviewer budget. Avoid tuning on same two predicates and calling it future generalization. If no distinct result, engineering case study. CUDA typed ABI is an adopted contextual producer decision, MLIR allocation identity is reusable semantic relation; neither is an unmet gap. C1 open, C2 gated; C3 adopted comparison limited to host replication, new unmet cross-substrate problem unestablished.

## Evidence inventory

| Run | Artifact | SHA-256 |
|---|---:|---|
| 50114723922 failed native | 17145165870 | 6bdbef17bbf16f3da6ad3051d48caec760892c6067818ecb8ad9fca07d9e865d |
| 50114723922 failed Dec | 17143977927 | 742b8654483e9bd9da06051640ddca143cc1e39c1c6e57214b237896da7ca713 |
| 50114956128 native | 17142644102 | d36aa5580b9687402f2cfdc5e2ed59b32a9d93fa7e7fe757ff520966aa45cfeb |
| 50114956128 Dec | 17144926931 | f7b3cdaa72a844dcc8eda3b8133d4539ae44f46d954be83a5b1245d5602b18f4 |
| 50115451017 native | 17145017101 | 99a75dd590bff18b7efc3dd7bd51b1294bfea99564c7f6507d925769fb4c5159 |
| 50115451017 Dec | 17143374001 | 0f1575ee25cd1e4c17e6a7d39d108b2baea4d7d30c3f1b97107c88dae2e3cbe2 |
| 50116169267 model | 17145581725 | 0da63661d20ed37e72ab9875069a78a47c0587a09aa6d439cf23108b752c6358 |

Digests from artifact metadata; archive byte verification separately tracked.

17 December checkpoint: [RESTRICTED_CONSUMERS.md](RESTRICTED_CONSUMERS.md) records #31 run 50119709243, 2022 exact historical local and 1010 root comparisons, public typed visitor; #32 run 50120318285, 2686 exact structural flag comparisons, 1574 definite local matches and 448 unknown without privileged inline-kind facts, all 2022 exact with facts; placement sensitivity 50120750412 passed, revised graph candidate has one privileged local node rather than four, strictly feasible owner-only request placement conditional on graph. No complete public traversal or general substitution claim, no actual provider-side inline-kind API. Prospective event selection frozen at Kani head 6eb6985c5ffe44593367a9c84bc0f02882b90b31; no new qualifying task change found, no prospective outcome. External cost first attempt incomplete, five available blocks replayed, no aggregate estimates. Prior archive 143 ZIPs/82 runs, one known empty. Three terminal research runs inventoried. Main and candidate unchanged; human budget, review, eligibility and novelty gates open.

19 December checkpoint: [inline-constant experiment](INLINE_CONST_SEMANTICS.md). A full original-Kani-worklist comparison on both compiler pins found 103 additional conservative positive root classifications out of 499 real roots when inline-kind facts were withheld; privileged-kind arm exactly matched all 505 roots per pin. Separately, a **private typed ConstDef::is_inline_const_block prototype** reproduced 1,010 root classifications and 2,022 current local decisions across both pins, using the restricted typed consumer (driver/worklist still privileged). All original successful ZIPs were digest-verified and replayed in CI 50464011554; three pre-experiment infrastructure failures preserved. The original 23-line candidate source blob is unchanged. This is not an upstream proposal, independent review, whole Kani proof or accepted overhead result. See PRs #33/#34.
