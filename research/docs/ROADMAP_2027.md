# The Rust semantic interfaces program — execution strategy v2



### Final canonical acceptance — 19 December 2026

The five automatically triggered checks on the canonical private research reference **all passed**, after source promotion:
[kit 50528098859](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50528098859) (46 unit controls plus compiler and installation jobs);
[Clippy 50528098855](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50528098855) (19 adapter controls, four native cases, correct detection of two introduced regressions with two unaffected controls, both original-output auditors passed);
[Kani 50528098865](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50528098865) (12 parser controls and 14 native Kani/CBMC proof results with two deliberately FAILED obligations, both auditors passed);
[native audit 50528098862](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50528098862) (16 independent mutation controls);
and [archive 50528098949](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50528098949), completed with all then-listed original artifacts SHA-256 verified.

Canonical Kani source artifact 17326440174 has the provider-advertised ZIP SHA-256 b93ec9067f2417b5322619b7e48a37527d6645de7bd31f7b8c6f85e8c39fbbb4, and canonical Clippy artifact 17325911443 has SHA-256 674deea1fa9655cd08b34daeac736e23aa8ae433ca67952d2658066638696bb8. The kit's original pinned-nightly and stable smoke artifacts are 17325966991 and 17325059401, with previously recorded identities. The final archival transfer and integrity report including these new canonical runs is a separate subsequent gate.

This is working **native-tool interoperability**, not a third-party adoption study or economic impact evaluation. The independent Kani/Clippy native parser verifies the recorded native result, not a proof of Rust compiler or verifier soundness. A one-page current project entry point is [NOW](NOW.md).

## P10 closure — native-output verification and permanent CI (19 December 2026)

**Two different existing Rust tools share one compatibility contract.** Clippy's reusable adapter now runs any selected Clippy lint on a caller-supplied Cargo manifest, with per-package source-location de-duplication, actual two-version compiler identity verification and a deliberate native-source regression. Kani builds stock, pinned upstream verifier sources and runs seven actual proof harnesses per compiler, including one deliberately refuted proof.

There are now two separate project-owned audit gates:
- The compatibility-kit core verify command independently checks report consistency, source declaration, compiler identity and original consumer logs.
- The [independent native replay module](../integrations/native_audit.py) separately reparses the original Cargo Clippy JSON or Kani+CBMC proof messages **instead of trusting either consumer adapter's JSON output**.

[Clippy final native audit CI 50527487051](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50527487051) passed four real semantic decisions, plus a controlled source mutation causing two correctly classified semantic regressions and two unchanged controls; both result bundles passed both auditors. [Kani final native audit CI 50527492746](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50527492746) passed all 14 native Kani/CBMC decisions (12 genuine successful proofs, 2 intentionally refuted false assertions), with both auditors passing. [Independent native parser controls 50527522054](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50527522054) passed 16 adversarial unit tests. Original artifacts: Clippy 17325552246 (ZIP SHA-256 76da7680964b831d2ce58a9e889f144fc7bd285ea2dc4266f7cb5c3dbc3fbb04) and Kani 17325563704 (SHA-256 a8724318fcf58b705b198e6376b0d534e931848b4e53b2c58a08947cb1584681). Git-backed archive transfer and integrity verification are separate gates.

**Usability and research claim boundary:** This is the first evidence that the same kit supports native diagnostics and formal proof results across two Rust tooling projects. The work remains project-owned and source-case selected; neither upstream maintainer has adopted the kit. The adapters are 168 Clippy and 269 Kani physical lines, reflecting a meaningful integration cost. Actual human savings, false alarms on previously unseen source changes, reduced real-world maintenance coordination and general software correctness remain unproven.

**New acceptance criterion for future work:** Do not call an adapter integration complete on report-JSON replay alone; where the native tool supplies its own result, register and independently check the original native result. [P10 complete evidence](COMPATIBILITY_KIT_P10_CONSUMERS.md). No public submission or main branch modification is authorized.


## P10: first two native analysis consumers (19 December 2026)

The Compatibility Kit now has end-to-end integrations with **two real existing Rust tools**, not only a purpose-built runtime fixture. [Clippy](../integrations/clippy/README.md) runs its native Cargo JSON lints on two compiler pins and a deliberate source-change control; [stock Kani](../integrations/kani/README.md) builds its pinned upstream source and runs actual CBMC proofs, including a deliberately refuted assertion. The same kit manifest and evidence auditor support both.

[Final Clippy CI 50526592571](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50526592571) passed: 19 parser/selector controls, four native positive/negative Clippy decisions, two deliberately changed-source regressions detected, two unchanged controls, and independent replay of both reports. [Kani CI 50525964334](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50525964334) passed: 12 native-output parser controls, **14 genuine proof outcomes** across two pinned Kani/compiler pairs, including two intentionally FAILED proof obligations, and independent replay of all outputs. Original CI failures are retained.

The Clippy adapter now accepts any Cargo manifest path and a Clippy lint identifier. These integrations are **project-owned pilot adapters**, not official upstream adoption, evidence that the projects saved engineer time, or a landed upgrade compatibility claim. The first actionable next task is to test the reusable adapter on a different existing Cargo project and quantify actual integration overhead. [P10 results and cost limitations](COMPATIBILITY_KIT_P10_CONSUMERS.md).


## Current execution priority — first usable Rust compatibility toolkit

**19 December 2026.** A new private developer-facing artifact, the [Rust Semantic Compatibility Kit v0.1](../compatkit/README.md), implements a source-pinned, task-relative semantic verification workflow. The [full executable research/product decision](COMPATIBILITY_KIT_MVP.md) records its scope and limits.

[Final private CI 50523340539](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50523340539) **PASSED in all four jobs**: 46 executable adversarial/unit tests; real Rust stable-compilation smoke; actual *distinct pinned November 23 and December 18 nightly* source fixture comparison with verified rustc commit hashes; original-log read-only replay on both smoke outputs; and isolated pip package installation of v0.1. The test corpus includes semantic false equivalence (two identically wrong results), unsupported decisions, invalid source hashes, malicious evidence paths, raw log tampering, Rust toolchain mismatch, build errors and source mutation. The pinned source artifact [17323828084](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50523340539/artifacts/17323828084) is a real two-Rust-version **smoke**, not a third-party analyzer upgrade.

**Evidence boundary:** We have an independently re-readable user-facing compatibility report for user-supplied semantic oracles; we do **not** yet have a real non-Kani consumer integration, measured avoided maintenance labor, a user-adoption study, or any new Rust compiler public API method. The next highest-value test is to integrate one independently motivated existing Rust analyzer and record its onboarding, false alarms, unknown decisions, and actual compiler upgrade/repair consequences. The P9 typed public lookup and the original 23-line accessor remain frozen as separate historical experiments. No public submission or main-branch change.


## Execution priorities: project-owned technical acceptance — 19 December 2026

The project itself owns all evidence review and private research acceptance. No independent organization or outside maintainer is needed to complete the project's experiments. We distinguish independently implemented/verified evidence from independent people. For contributions to upstream Rust or Kani, the respective owners and applicable policies decide acceptance. No generated upstream contributions or external outreach are authorized by internal approval.

The new P5 experiment is a **causal precondition** for claiming P2/P4 proved exposure of the two modified trait-lookup functions. Successful end-to-end proofs on a source build do not establish that the edited functions were traversed. P5 tests actual runtime call traces and two separately poisoned helpers; the result remains pending until CI and independent evidence replay establish it. If the selected corpus does not hit both sites, record that null outcome rather than retconning previous P2/P4 successes as causal evidence.

A second auditor independently replayed the *original* P2/P4 archived Kani+CBMC ZIPs under [CI 50501075639](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50501075639): two original ZIPs, 44 total real-harness outcomes, four deliberate expected failures and ten mutation controls passed. It is an in-project, separate implementation check, not external sign-off. Keep [internal acceptance criteria](INTERNAL_ACCEPTANCE.md) and [private semantic review packet](TRAIT_LOOKUP_REVIEW_PACKET.md) as the current decision basis.

**Next, if P5 succeeds:** independently verify original trace and fault-marker bytes, extend an unseen target-identity/namespace corpus only when the causal coverage gap justifies it, then measure actual modification and compatibility costs. **If P5 fails:** stop any claim that the P2/P4 harnesses exercised both modified functions; reallocate toward the *actual* source-path caller, preserving the negative result. Do not expand rustc_public API simply to increase test counts.


**Decision date:** 19 December 2026. **Status:** Private research. This document supersedes priorities in `ROADMAP.md` where they conflict; it does not erase historical commitments, authorize upstream submissions, or imply any external review has occurred.

## North star and the strategic constraint

**Build the smallest trustworthy semantic infrastructure that makes independent experimentation in complex computational systems measurably more possible, while lowering coupling and maintenance costs.**

Rust and Kani are our first industrial test. Our current 23-line `DefId::required_consts` accessor is an experimental *observation boundary*, not a standalone platform. The broader ambition is independent consumers that formulate new analyses and survive provider evolution under explicit contracts, checked against the compiler's authoritative semantics. It is not to fork Rust, maximize exported compiler state, or maintain our own substitute interface when the Rust ecosystem already has a viable owner.

The central operational question is **what new useful downstream work occurs under a frozen producer interface, and what real adaptation burden disappears?** Until independently demonstrated, reduced coordination remains a hypothesis. Semantic fidelity, coverage, cost, consumer independence, public API suitability, adoption and scientific novelty are distinct results.

## Baseline: evidence already earned

- The original 23-line public accessor preserves the selected required-constant operands; A1–A3 passed their frozen selected-scope gates. It removes one direct internal extraction call while retaining internal traversal and other dependencies.
- Two pinned compiler revisions and three real libraries supported detailed projection, availability and contextual-classification experiments. Their applicability beyond these selected cases is unestablished.
- A separately compiled typed public consumer reproduced 2,022 historical local decisions and 1,010 historical whole-root decisions. The current contextual implementation reproduced 2,686 observed substituted parameter-flag computations. Withholding inline-const classification caused 103 additional conservative positive root classifications in the selected 499 real roots per compiler revision. A separate *private* prototype of `ConstDef::is_inline_const_block` reproduced 1,010 current whole-root decisions and 2,022 local decisions. It was **not** submitted or validated for upstream stability.
- Two distinct six-block Smallvec campaigns passed all 108 selected application verification executions, and the original raw replay and archive integrity checks passed. This characterizes a pinned workload; no stakeholder has accepted a cost budget.
- Existing E8 Lean theorems establish ordinary abstract results and do not verify Rust code or imply new mathematics. The prior-art screen identifies substantial results in abstraction, determinacy, interfaces and optimal observations.
- A historical Kani upgrade screen found **no established avoided extraction repair**. We must treat this as substantive negative evidence.
- The entire private experimental archive is versioned and checked. `main` and the original candidate stay frozen. The growing private draft-PR set is an evidence history, **not** a measure of progress.

## Program outcomes and concrete falsification

| Outcome | Positive evidence | What does **not** qualify | Stop/pivot rule |
|---|---|---|---|
| **S1 — Contract utility** | A real downstream task requires a precisely identified semantic distinction, and a responsible provider reviewer agrees on an appropriate contract and test scope. | Self-identified API gap, line count, or tests written for the proposed accessor. | If existing public APIs suffice or provider owners judge the added maintenance unjustified, do not advance this API. |
| **S2 — Independent consumer progress** | A separately compiled consumer implements a meaningful task change under a frozen provider surface, keeps all direct privileged semantic queries out of its restricted component, and reproduces an independent reference with explicit unknown/coverage accounting. | A driver that supplies the answer via internal oracle, snapshot replay, or local predicate equality alone. | If a privileged side input is necessary, record the missing contract and classify the task as blocked. |
| **S3 — Reduced evolution coupling** | A real provider upgrade and a real consumer change are audited independently, with matched source/build/outcome evidence; an observable repair or dependency burden disappears, after counting provider contract maintenance. | Fewer lines, fewer mentions of `rustc_private`, or attributing unrelated repairs to the accessor. | A zero-benefit or negative net-benefit finding halts claims of maintenance reduction and may end the proposal. |
| **S4 — Responsible adoption** | A human independently understands/reproduces key claims, an authorized reviewer supports the scope, applicable contribution policy is satisfied, and a real downstream project adopts or trials the contract. | AI-authored public outreach, private PR counts, or GitHub CI success alone. | No upstream submission or merge before explicit human decision. |
| **S5 — Defensible scientific contribution** | A result or counterexample that surpasses known abstraction/interface/evolution baselines under exact assumptions, supported by a second genuinely independent substrate. | Repackaging standard query determinacy, information hiding or full abstraction under a new name. | If novelty fails, publish only a proportionately scoped engineering case study under applicable authoring policies. |

## The next 90 days: four bounded workstreams

### Workstream 0 — Contract ownership and actual demand (critical path)

**Days 0–14.** Prepare one human-facing *private briefing*, not a generated public message, including the exact 23-line patch, specification, three-arm stock control, representative benchmark, known failures, remaining internal dependencies, and the separately evaluated inline-kind alternative. The human project owner should personally understand the implementation and policies before any external communication.

Ask an actual Kani tool developer and a `rustc_public` interface owner, using human-authored language, which precise semantic task is currently blocked, whether the existing public visitor/driver already solves it, what contract they would maintain, and what compatibility/overhead budgets are defensible. Record distinct answers, uncertainty and negative feedback. A user study or prearranged review is not something a private AI-run CI can substitute.

**Gate:** one independently confirmed task and one plausible provider-side contract owner. If absent, archive the candidate as a well-validated engineering experiment and redirect to another documented bottleneck.

### Workstream 1 — Real evolution, not hypothetical savings (first autonomous technical gate)

**Days 0–21.** Audit an actual Kani compiler-upgrade proposal against an immutable source snapshot, explicitly checking extraction paths, retained internal dependencies and test changes. The first observational case is upstream PR #5344: base `9bf41c80c4f6aa222b437f0bcf80d15c632b2867`, head `e5998cb6b4294dc57ae6c0f9fa95474832b7c632`, opened 18 December and currently proposed rather than merged. A read-only automated source audit with negative-control tests is implemented in `evolution/upgrade_audit.py` on a separate private branch; no upgrade labor savings will be imputed from an unchanged classifier.

Follow with a *prospectively frozen* chronological selection of the first qualifying later provider/interface change **after this cutoff**. Track every screened candidate and reason for exclusion. The experimental unit is a versioned upstream change and the associated consumer adaptation, **not** a CI job or source line. Separate the cost of the new public contract from any removed internal dependency. Actual human repair time is unknown until measured independently; source diff counts are structural proxies.

**Gate:** a precise, independently auditable maintenance counterfactual or explicit negative result, with all changed/unaffected dependencies classified and source evidence archived. Absence of prevented repairs is a valid outcome.

### Workstream 2 — One consumer that can genuinely evolve

**Days 14–45, dependent on Workstream 0 task selection.** Freeze an exact provider contract before coding the next task. Select a meaningful downstream task *from independently documented demand*, not based on our candidate's observed successes. Implement it in a separately compiled restricted consumer crate with an explicit allowed-import list, an enumerated set of provider operations, and a driver considered a separate privileged trust domain. Record every fallback/unknown and reject answer-encoding or task-specific internal side channels. Compare stock, candidate and restricted architecture using matched input identities and reference outcomes; include negative controls, compiler version, coverage and resource constraints.

**Gate:** task-relative equivalence and useful coverage under the declared boundary. If the driver still supplies task conclusions through private queries, classify the entire architecture as only partially independent, even when local decisions match.

### Workstream 3 — Independent review, adoption decision and scientific differentiation

**Days 45–90, conditional on earlier gates.** An independent human performs the clean-environment reproduction packet and supplies a signed/attributed outcome record, including disagreements. Only after a real reviewer agrees on the maintenance/soundness scope and the applicable Rust and Kani contribution policies are personally checked should upstream activity be considered. Generated comments/docs and review-intended LLM-created code are constrained by Rust policy; no automatic public communications, PRs or merges.

Prepare a scientific *problem statement*, not a preemptive grand theory: restricted clients, version-relative semantic availability, permissible provider queries, obligation to preserve observable execution, cost/coverage budgets and independent evolution. Compare concrete baselines from query determinacy, abstract interpretation, interface automata, regression verification, schema evolution and software modularity economics. A genuine second system is selected only when another independently owned tooling task has unmet semantic requirements and a reproducible test.

**Gate:** choose one of three outcomes: **(i)** small upstream contribution with human review, **(ii)** independent tooling experiment with a confirmed new bottleneck, **(iii)** closed, documented negative result. Do not equate any of these with ecosystem-level decentralization.

## Longer horizon: one year and beyond

**3–6 months:** Demonstrate at least one externally sourced new analysis under the frozen public boundary and one real provider-version transition with explicit compatibility tests. Maintain a human-readable conformance record specifying expected observations, availability, error/unknown behavior, session lifetime and allowed contextual transformations.

**6–12 months:** Conditional on external uptake, test the same contract discipline with a second separately governed consumer or distinct substrate. Report direct coupling, producer-owned guarantees, independent modification rights and real repairs saved. Prefer integration with the existing `rustc_public`/driver roadmap over a competing package.

**12–36 months:** Only if multiple users and version transitions validate the model, work toward a *semantic commons*: small, publicly owned and versioned operational contracts, conformance suites, reproducible compatibility evidence, and permission-light experiments for specialized analyzers. The system should reduce centralized coordination while preserving a trusted language-semantic authority. This is the north star, not a feature list currently promised or implemented.

## Technical decision methodology

For each candidate interface I, report a **Pareto frontier** over (a) provider implementation and maintenance obligations, (b) client privileged access and adaptation burden, (c) downstream task correctness/coverage, (d) versioned compatibility failures, and (e) runtime/resource costs. Stakeholder-dependent weights must be obtained from stakeholders, not invented. A proposed interface is favored only after comparing an existing-public-API-only implementation, narrow typed fact, broad metadata representation and status-quo internal integration for the *same* independently specified task.

Do not infer soundness from exact test counts; the authoritative compiler and any trusted conversion/query remain part of the trusted computing base. Session-valid handles are not stable cross-version identities. `None`, `Some([])`, unknown, and a definite negative decision have different contracts.

## Operating rules and research integrity

1. One canonical private reference, one central issue and **at most one active hypothesis per major experiment**. The historical 37 draft PRs are an evidence archive; no bulk closing or rewriting until the human owner decides. Avoid additional PRs for documentation-only checkpoints.
2. Before experiment execution, freeze the relevant upstream commit(s), client task, comparison arms, verifier/oracle, failure controls, eligible corpus, metrics and selection logic. If the event was discovered first, label the study **retrospective/observational**. Preserve all failed attempts and original data.
3. Distinguish machine-tested implementation fidelity, abstract Lean proofs, independent human reproduction, accepted public API guarantees and ecosystem impact. Each is a separate assertion with separate evidence.
4. No public comment, review request, code contribution, release, grant of rights or change to `main` from this private AI-assisted workflow. External actions require the human author's explicit decision and the applicable policy process.
5. Update the executive status and decision log only when the evidence changes a real decision. Stop running further benchmark repetitions after acceptance of a selected-workload measurement; reopen only for a new independently demanded workload or predefined reviewer gate.

## Current decision

**Continue with an adoption-and-evolution program, not another abstraction-building program.** Keep the initial accessor frozen. The [#5344 audit](UPGRADE_CASE_5344.md) and [two-order source replay](TRANSFER_5344.md) are complete. The [next landed channel transition](NEXT_TRANSITION.md) has a frozen selection rule. Assess [Kani #4252 and #4876](INDEPENDENT_USE.md) with independent owners before choosing a task. Favor the existing public lookup route if it satisfies an independently confirmed need. The immediate human deliverable is a first-party review of the patch, policy and the relevant interface owner. These workstreams are complementary; neither substitutes for the other.


### 19 December P0 execution outcome

The new [public-only trait-lookup experiment](P0_TRAIT_LOOKUP.md) succeeded on 70/70 selected item/absence outcomes per compiler pin using no added provider API. Typed associated-item names failed the raw-identifier control, while the existing public definition-name query restored exact Kani-source matching. This is a material engineering finding and an instance of consumer-defined functionality under the frozen public surface. S2 is advanced only for a narrowly restricted lookup; path parsing, trait discovery, instance selection and other Kani dependencies are outside the claim. S1 maintainer demand, S3 measured evolution burden, S4 adoption and S5 novelty stay open. Stop proposing additional Rust API until an independently confirmed unresolved task justifies it. The next leverage point is owner assessment of printed-name semantics and the two real Kani callers, not more self-selected benchmarks.


### 19 December P1 in-tree consumer integration

The P0 separate public consumer now has an actual, narrow Kani in-tree counterpart: a two-helper source refactor on pinned 9bf41c8. Both original and modified compiler passed 18 selected named resolver tests in [CI 50480049093](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50480049093); no new Rust API was introduced. See [P1](P1_KANI_INTEGRATION.md). The result validates build and existing unit-test parity, not dynamic name-resolution correctness, whole Kani verification or net maintenance benefit. Preserve the two failed baseline linker attempts as engineering evidence. S1 maintainer demand, S3 measured evolution cost, S4 human adoption and S5 scientific novelty stay open. Next technical work must test real caller semantics or an independently accepted use case, not add unrelated projections.


### 19 December completed P2–P4 execution

Consumer independence now extends from the public-only P0 component and the actual P1 Kani compiler build to real Kani/CBMC outcomes. [P2](P2_KANI_E2E.md) confirmed ten existing positive harnesses and one negative assertion in **each** source arm on November Rust. [P3](P3_KANI_PROPOSED_UPGRADE.md) established selected 18-test named unit-test parity across four compiler/client arms, checking the archived original baseline with content-addressed ZIP evidence. [P4](P4_KANI_E2E_PROPOSAL.md) established the same ten-plus-one real Kani/CBMC outcomes in each arm on the unmerged December compiler proposal. The corpus was not changed to fit observed outcomes; P2's first harness-selection failure and the explicit --exact correction remain preserved.

This clears a narrow technical gate for independent use of existing public semantic observations, with **zero new Rust provider API methods**. It does not complete S1: no owner has independently confirmed desired adoption, legal/policy eligibility or exact lexical-name guarantees. It does not complete S2 beyond the known-trait selection responsibility: driver, trait/impl discovery and execution remain privileged. S3 requires measured repair work under an actual landed transition and provider-side contract cost. S4 requires independent human reproduction/adoption and S5 a novel result. These are decision gates, not invitations to keep expanding generated test matrices.

**Immediate priority:** the [private human review packet](TRAIT_LOOKUP_REVIEW_PACKET.md) and [independent acceptance checklist](HUMAN_REVIEW_GATE.md). Freeze the provider accessor, retain all errors and original raw archives, leave the first landed transition selector unchanged, and stop further self-selected benchmark or API expansion pending an independent owner task.


### 19 December P5: causal exposure closed for selected harnesses

[P5 execution](P5_CAUSAL_EXPOSURE.md) succeeded: six pinned real Kani positive proof tasks passed with runtime tracing, yielding 37 legacy and 37 public-based helper calls across those tasks. Two independent targeted helper fault variants each changed the behavior of two fixed bar-method harnesses, with unique injected error markers and separate binary hashes. This closes the causal *reachability* gap for those six selected cases. It does not prove that the migration resolves every identifier correctly, eliminates the remaining compiler-internal driver or saves labor across a landed compiler update. Archive the original P5 ZIP and reparse its logs by an independent project-owned checker before internal evidence signoff. Then prioritize cross-version behavior and resource/cost accountability, not new Rust API methods. No external acceptance is required for internal research; upstream ownership is an independent institutional question.


**P5 internal evidence gate closed:** [archive 50501356529](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50501356529) preserved the original P5 artifact, and [independent raw replay 50501522075](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50501522075) passed a separate code path reading actual per-harness logs, exactly 37 calls of each modified Kani trait helper, all four intentional source-poison hits and six successful proofs. The claim is causal *reachability and sensitivity in the selected Kani tasks*, not universal item-selection correctness, net maintenance savings or third-party endorsement. Further work must resolve semantics uncovered by typed/raw-name differences and actual evolution costs, not fill time with redundant test counts.


### New P6 limitation and diagnosis priority — 19 December 2026

The investigator-designed [P6 raw-identifier challenge](P6_IDENTIFIER_SEMANTICS.md) failed on both unchanged Kani baselines at trait-stub attribute resolution: requested r#async not found inside the declaration trait. The Kani/CBMC prover was never reached for this fixture; there is no success to count and no refactored-source effect to attribute. Retain all four failed original CI artifacts. This is a useful stress test of the actual semantic boundary: exact lexical spelling and compiler item naming must be understood from original compiler observations. Next execute a separate pinned diagnostic of requested and declared item names in the original Kani resolver. Decide on a minimal Kani-side normalization only from observed mechanism. No additional rustc_public API is automatically justified. Internal project owners retain acceptance authority; evidence gaps are factual stop conditions, not outside-review dependencies.


### P7 diagnostic closes the raw-identifier mechanism question — 19 December 2026

The [source-pinned P7 original-Kani diagnostic](P7_IDENTIFIER_DIAGNOSIS.md) passed across both compiler pins: a raw identifier queried as r#async is represented in the associated-item candidate path and symbol name as async. That exact mismatch explains the selected P6 failure in the legacy trait lookup. The diagnosis recorded the original error without modifying compiler semantics. Next [P8](https://github.com/fraware/rust-semantic-interfaces/blob/review/p8-raw-name-repair/docs/P8_RAW_NAME_REPAIR.md) is a new post hoc repair experiment; it must preserve the identical six pre-registered P6 proof expectations under corrected original and corrected public-interface Kani versions, both compilers. If the repair fails, preserve it and isolate the cause. An unmerged December proposal and controlled private tests provide no avoided human maintenance-labor estimate. All internal technical acceptance belongs to the project team.


### P8 repaired raw identifier challenge — 19 December 2026

The [P8 source correction](P8_RAW_NAME_REPAIR.md) succeeded on the exact P6 fixture, with original and P1 public-based Kani both compiling/using the same small raw-name spelling policy. Across the two pinned Rust compilers, each of the four source/clock arms passed four positive Kani/CBMC proof harnesses and correctly failed two wrong-target/nonvacuity controls; no Rust compiler API was added. This is post-diagnosis, not held-out generalization, and it does not convert the original P6 failure into a pass. Next investigate the preferable **typed semantic name contract**, where the consumer canonicalizes source raw spellings and compares them against existing typed AssocKind names, avoiding public definition-path formatting. Such an alternative needs a separate registered comparison and original artifact reparse. A successful alternative would reduce reliance on compiler display formatting, further serving the smallest trustworthy semantic interface north star. Do not infer net maintenance savings from proposed #5344 and do not seek external reviewers as an internal approval gate.


### Internal P9 decision: typed semantic names are the preferred smallest contract

The P9 comparison [CI 50504149062](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50504149062) showed that Kani's original P2 regressions and the new P6 raw/Unicode/namespace adversarial fixture retain 68 selected real Kani+CBMC outcomes across old/proposed compiler pins and path-public versus typed-public resolver variants. It registered no Rust provider API change. The typed-public variant removes DefId::name() string presentation dependency from selected trait-associated member lookup and instead matches the canonicalized queried identifier to an existing typed public AssocKind name. [P9 scope and executed result](P9_TYPED_ITEM_NAMES.md). Internally favor this contract over both the earlier 23-line retained-constant proposal (distinct task) and P1's path-string lookup for the trait-name task: each has its own cost and use-case, so do not equate tasks in an artificial single ranking. The distinction is that this *new task* needs zero new Rust provider methods. Next independently reparse both original P9 ZIPs, then freeze this selected consumer boundary and seek a genuine independent consumer evolution or actual landed repair event for maintenance causation. Avoid endless repetitions of known fixtures, speculative compiler API surface and unverifiable claims of net human labor saving. External Kani/Rust policy remains relevant only for a public contribution, not technical acceptance owned by us.


### P9 evidence gate passed; shift to actual independent evolution (19 December 2026)

P9 is **internally accepted for its selected task-relative engineering scope**, after independent direct original-ZIP verifier [50505922712](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50505922712) and independent Git-backed replay [50506073877](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50506073877) both checked every underlying original Kani/CBMC proof record, 56 successes and 12 deliberate false cases across four arms, plus ten negative parser tests. The durable archive [50504625433](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50504625433) passed for 205 original ZIPs from 116 inventoried terminal runs. The typed-public lookup is the preferred implementation for the current Kani task, not a basis for a fresh Rust API.

**Priorities reset:** (1) Preserve P0–P9 and the original P6 failure; freeze further variants on the known synthetic/regression corpus. (2) Observe the next **landed** Kani toolchain transition according to the pre-registered selector and measure real stock/client repair obligations and provider contract maintenance; leave a null or blocked result untouched. (3) Only undertake another consumer task when an existing independently motivated downstream function genuinely requires a new semantic contract. (4) For any research generalization, distinguish source observation, task adequacy, causal runtime exposure, independent artifact checking, qualified human interpretation, adopted upstream compatibility commitment and actual measured maintenance economics. Internal acceptance belongs to the project; upstream contribution policy and authorization are separate.
