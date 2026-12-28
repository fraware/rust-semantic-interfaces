# Rust semantic interfaces

Which compiler observations does an independent Rust tool need to preserve its decisions across upgrades?

**[Try the Rust Semantic Compatibility Kit](release/README.md)** · [Build the standalone distribution](release/MAINTAINERS.md) · [Research record](docs/NOW.md)

For the documented quickstart, extract the candidate first. This branch also contains the private research archive.

```sh
work=$(mktemp -d)
python3 release/export.py "$work/kit.zip"
python3 -m zipfile -e "$work/kit.zip" "$work/kit"
cd "$work/kit"
```

## Research history

The entries below record individual experiments and their limitations. The standalone kit ships separately from these materials.

## P29.7 | Generated boundary checks

[Study and candidate repair](docs/P29_7.md) · [Evidence](evidence/p297/results.json)

Kani found a second hifitime overflow. The adapted generator reproduced it
and missed both concealed changes. Keep full verification enabled.
Run `python3 -O integrations/p297/audit.py` to check the archive.

## P29.6 | Repeated calls and proof scope

[Historical replay and costs](docs/P29_6.md) · [Evidence](evidence/p296/results.json)

The experimental screen handles later calls and loop iterations.
Full verification stays enabled. Run `python3 -O integrations/p296/audit.py`
to recheck the archived results.

## P29.5 | Path-sensitive verification

[Historical repairs and timings](docs/P29_5.md) · [Audited results](evidence/p295/results.json)

The experimental probe distinguishes excluded paths from unchanged results.
Keep full verification enabled. Run `python3 -O integrations/p295/audit.py`
to recheck the archived comparison.

## P29.4 | Assertion dependencies

[Historical replay and limitations](docs/P29_4.md) · [Site results](evidence/p294/results.json)

The experimental graph localized the changed assertion in Mudcrab #806.
The conservative screen added no reuse over unchanged files.
Run `python3 -O integrations/p294/audit.py` to recheck the archived results.

## P29.3 | Input constraints and conditional draws

[Comparison and limits](docs/P29_3.md) · [Paired records](evidence/p293/results.json)

The experimental emitter uses supported source restrictions to sample inputs.
Run `python3 integrations/p293/audit.py` to recheck the archived comparison.

## P29.2 | Structured input generation

[Supported inputs and replay](docs/P29_2.md) · [Development results](evidence/p292/results.json)

The experimental emitter constructs typed inputs for existing assertions.
Run `python3 integrations/p292/recheck.py` for the offline audit.

## P29.1 | Automatic repository binding

[Development results and limits](docs/P29.md) · [Evidence counts](evidence/p29/results.json)

The scanner identifies candidate tests from Cargo repositories. Native runs
and LLVM coverage distinguish workspace execution from assertion reachability.
Run `python3 integrations/p29/checks/audit.py` for the offline audit.

## P28 | Executable checks derived from verification assertions

[Results and replay instructions](docs/P28.md) · [Archive inventory](evidence/p28/manifest.json)

A generated test recovered the known Logical-DB mismatch. The frozen generator
ran in two of four additional projects. Later diagnostics remain separate.
Run `python3 integrations/p28/audit.py` for the offline check.

## P27 | A counterexample beyond a repaired Kani proof

[Historical evidence and limits](docs/P27.md) · [Offline results](evidence/p27/results.json)

A historical Logical-DB decoder accepted 19 bytes and reproduced 18.
A local candidate passed separate bounded acceptance and rejection checks.
The study also recovered nine Hifitime input classes and measured evidence
reuse in both execution orders. Human maintenance savings remain untested.

## P26 | Does a passing proof still exercise its models?

[Findings and reproduction](docs/P26.md) · [Inspect a proof](compatkit/README.md#inspect-kani-model-reach)

Three Hifitime models became unreachable after an intentional input change.
Two Cobalt proofs demonstrate why an aggregate witness can miss partial
reach. Native Kani and the kit tied on two external witness additions.

## P25 | When a passing Kani proof stops exercising its model

[Evidence and limits](docs/P25.md) · [Check required covers](compatkit/README.md#check-a-kani-model-obligation)

Two controlled examples retained successful proofs across three historical
Kani releases while required model coverage disappeared. Production checks
also caught four changes hidden by a stable replacement. Keep a named
reachability check and a separate property on the real implementation.

## P24 | Discovering changes across crates

[Results and limits](docs/P24.md) · [Run discovery](compatkit/README.md#discover-external-call-changes)

Two downstream suites exercised file-lock calls 29 times while all 101
tests passed. A compiler transition bypassed the dependency implementation
on every observed execution. Upstream qualifications restored it.
Native MIR confirmed both changes. Maintainer time savings remain open.

## P23 | Instantiated calls across compiler histories

[Evidence and decision](docs/P23.md) · [Replay captures](compatkit/README.md#compare-instantiated-calls)

Five compiler snapshots exposed two file-lock provider changes. Targeted
native checks matched the observer on the revised machine trial and both
Kani pins. Keep native checks as the default. Human benefit remains open.

## P22 | Direct compiler observations

[Results and decision](docs/P22.md) · [Run the observer](compatkit/README.md#inspect-a-compiler-selected-call-directly)

A real file-lock call selected the same method on two nightly endpoints
and a different method in between. The observer generated the upstream
qualification. A separate inherited-method counterexample limits what
matching body identity establishes. Keep the adapter experimental.

## P21 | Repository binding and maintenance cost

[Results](docs/P21.md) · [Experimental planner](compatkit/README.md#plan-repository-qualifications)

Native Cargo and Clippy remain the default. The frozen planner handled
a complex synthetic example but missed historical repairs. See the
separate experiments on recovering missing identity information.

## P20 | Method resolution

[Evidence and adoption decision](docs/P20.md) · [Run a check](compatkit/README.md#check-a-registered-method-call)

Rust 1.89 changed the method selected at a file-lock call in ironbarrel.
All 18 library tests passed on both releases. The kit can check a registered
call and validate a qualification on both toolchains.

## P19 | Matched native tests

[Results and decision](docs/P19.md) · [Generate a test](compatkit/README.md#generate-a-native-unit-test) · [Historical compiler repair](integrations/p19/qualify.patch)

Keep native tests as the default. The kit matched equally targeted
Rust assertions where it ran and added machine time. Three explicit
trait calls fixed a historical method-resolution failure on two revisions
across three Rust releases.

## P18 | Offline edit review

[Results](docs/P18.md) · [Run it](compatkit/README.md#review-existing-cargo-diagnostics) · [Evidence](evidence/p18/)

The offline command reuses Cargo diagnostic streams. Generated Rust
checks distinguished seven observed changes from four matches in
selected reductions. All four controls triggered review. Keep native
CI and use targeted checks where the expected behavior is known.

## P17 | Full downstream comparison

[Decision and measured costs](docs/P17.md) · [Protocol](docs/P17_PROTOCOL.md) · [Evidence](evidence/p17/)

Keep native Cargo and Clippy as the default. Native checks completed
two of three decisions. The frozen check-fix command completed none.
All three edits broke Rust 1.86 builds. DataProf's 130 tests passed
across a change in zero-interval behavior.

## P16 | Testing automatic edits

[Results and replay](docs/P16.md) · [Run check-fix](compatkit/README.md#test-an-automatic-edit)

Both P15 misses now yield validated manifest patches. On four frozen examples
Clippy changed three. Each edit compiled and failed its challenge assertion.
All three controls passed. One example produced no edit.

## P15 | Tested minimum-version repairs

[Results](docs/P15.md) · [Frozen protocol](docs/P15_PROTOCOL.md) · [Run the command](compatkit/README.md#diagnose-a-clippy-upgrade-against-a-supported-rust-version)

The revised command recovered all four known repairs. It produced two
independently validated patches on four new downstream reductions, including
one of three new lint families. Keep native tests. An automatic edit compiled
on a supported release and changed a tested resource ID from 1 to 2.
Human time savings remain unmeasured.

## P14 | Frozen transfer result

[Evaluation and decision](docs/P14.md) · [Protocol](docs/P14_PROTOCOL.md) · [Preserved evidence](evidence/p14/github-actions-artifact-17433266219.zip)

P13 returned **zero patches for four confirmed repair opportunities** in
reduced examples from new downstream projects. Two blocked on compiler
summaries and two on multipart suggestions. Keep native CI. The single-case
P13 result below is historical. No maintainer time saving has been measured.

## P13 | Diagnose a Clippy upgrade and test a repair

[Command guide](compatkit/README.md#diagnose-a-clippy-upgrade-against-a-supported-rust-version) · [Results and limits](docs/P13.md) · [CI](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50785536110)

The installed diagnose command tests a single Clippy suggestion against a
maintainer-supplied minimum Rust version. On the P12 case it reproduced
E0658 and generated a tested Cargo.toml patch. Human time savings are open.

## P12 | A lint fix that breaks Rust 1.86

[Historical replay and costs](docs/P12_RESULTS.md) · [Passing CI](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50782175240)

On an isolated function from anofox-regression, Clippy 1.90's automatic fix
reproduced the 1.86 compilation failure. Declaring the minimum Rust version
kept both lint jobs green. The probe now supports optional lint registration
checks. Retain native CI. Maintainer time savings are unmeasured.

## P11 | Downstream Clippy comparison (21 December 2026)

[Results and reproduction](docs/P11_DOWNSTREAM.md) · [Passing CI](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50779319722)

On pinned rustc-hash 2.1.5 the kit matched all four direct Clippy observations.
The native auditor now identifies the diagnostic sites for the registered lint.
The two deliberately changed cases tested policy enforcement. A compiler-induced
change and maintainer time savings are still open questions.

## P10: first two native analysis consumers (19 December 2026)

The Compatibility Kit now has end-to-end integrations with **two real existing Rust tools**, not only a purpose-built runtime fixture. [Clippy](integrations/clippy/README.md) runs its native Cargo JSON lints on two compiler pins and a deliberate source-change control; [stock Kani](integrations/kani/README.md) builds its pinned upstream source and runs actual CBMC proofs, including a deliberately refuted assertion. The same kit manifest and evidence auditor support both.

[Final Clippy CI 50526592571](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50526592571) passed: 19 parser/selector controls, four native positive/negative Clippy decisions, two deliberately changed-source regressions detected, two unchanged controls, and independent replay of both reports. [Kani CI 50525964334](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50525964334) passed: 12 native-output parser controls, **14 genuine proof outcomes** across two pinned Kani/compiler pairs, including two intentionally FAILED proof obligations, and independent replay of all outputs. Original CI failures are retained.

The Clippy adapter now accepts any Cargo manifest path and a Clippy lint identifier. These integrations are **project-owned pilot adapters**, not official upstream adoption, evidence that the projects saved engineer time, or a landed upgrade compatibility claim. P11 follows up with a downstream comparison. [P10 results and cost limitations](docs/COMPATIBILITY_KIT_P10_CONSUMERS.md).


## First developer-facing deliverable (19 December 2026)

**[Rust Semantic Compatibility Kit v0.1](compatkit/README.md)** is a private, installable command-line utility for testing an existing Rust analysis against two compiler versions using an explicit semantic oracle. It records compiler and declared-source SHA-256 identities, classifies regressions, missing capabilities and infrastructure failures, produces a usable report, and separately rechecks the original evidence bundle. [Full rationale](docs/COMPATIBILITY_KIT_MVP.md).

[Four-job CI 50523340539 passed](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50523340539): 46 adversarial tests, stable and two-distinct-pinned-nightly Rust smoke checks, independent report replay and private package installation. The public compiler surface was unchanged. This **is not yet an external-tool adoption or maintenance-savings result**.


## Internal verification and acceptance ownership — active 19 December 2026

**The project team owns all independent technical checks and private research acceptance.** Independent here refers to the provenance and methodological independence of evidence: separate implementations, a second verifier of original artifacts, controlled negative cases, exact compiler pins, and source-level and runtime perturbations where claims are causal. It does not assert third-party peer review. Our internal acceptance is controlled by our documented criteria, not contingent on obtaining a Kani or Rust maintainer reply.

The path to upstream submission is separate: Rust and Kani maintainers own their repositories, contribution policy, interface commitments and eventual acceptance. Their approval is necessary for an accepted upstream contribution, not for private testing or our internal technical decision. Avoid unsupported public adoption claims.

[Acceptance framework](docs/INTERNAL_ACCEPTANCE.md) · [independent Kani/CBMC replay](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50501075639) · [causal P5 protocol](https://github.com/fraware/rust-semantic-interfaces/blob/review/p5-resolver-causal-coverage/docs/P5_CAUSAL_EXPOSURE.md).


**Private research reference — consolidated 15 December, strategy reset 19 December 2026.** This branch consolidates the full source trees of the exploratory and standalone review families, rather than merging their draft PRs. No upstream submission or license grant. The original source snapshots and history remain intact.

## Mission

Identify, design and validate the smallest semantic infrastructure that enables trustworthy independent innovation within complex computational systems. Rust and Kani are the initial industrial substrate. Our first concrete result is a 23-line experimental required-constant accessor that removes one category of internal MIR extraction dependency in Kani; it does not eliminate all compiler-internal dependencies or prove ecosystem decentralization.

## Start here

| Document | Purpose |
|---|---|
| [Project charter](docs/CHARTER.md) | Original motivation, scope, research questions and success criteria |
| [Strategic execution roadmap v2](docs/ROADMAP_2027.md) | North star, four bounded workstreams, falsification and 3–36 month horizons |
| [P0 independent trait lookup](docs/P0_TRAIT_LOOKUP.md) | Stock-public consumer, two-pin exact oracle comparison and five preserved failed runs |
| [P1 actual Kani resolver migration](docs/P1_KANI_INTEGRATION.md) | Two real lookup functions compiled, 18/18 named unit-test parity and preserved baseline linker failures |
| [P2 real Kani+CBMC verifier](docs/P2_KANI_E2E.md) | Ten upstream proof harnesses and one deliberate negative per original/migrated November compiler arm |
| [P3 proposed upgrade source compatibility](docs/P3_KANI_PROPOSED_UPGRADE.md) | Four-arm selected named compiler unit-test parity, 18 tests per arm |
| [P4 proposed upgrade CBMC verifier](docs/P4_KANI_E2E_PROPOSAL.md) | Ten upstream proofs and one deliberate negative per proposed December arm |
| [Private human decision packet](docs/TRAIT_LOOKUP_REVIEW_PACKET.md) | Exact observation semantics, remaining internal dependencies, maintainer gates and stop rules |
| [Independent use brief](docs/INDEPENDENT_USE.md) | Kani #4252 and #4876, existing API alternatives and human decisions |
| [Upgrade transfer replay](docs/TRANSFER_5344.md) | Exact two-order edit comparison and provider patch checks |
| [Next toolchain transition](docs/NEXT_TRANSITION.md) | Frozen selection rule, consumer ledger and matched controls |
| [Live Kani upgrade case](docs/UPGRADE_CASE_5344.md) | Source-grounded negative maintenance result, pinned upgrade and CI evidence |
| [Human review gate](docs/HUMAN_REVIEW_GATE.md) | Questions and acceptance record for independently owned task and provider contract |
| [Current status](docs/STATUS.md) | Measured results, negative findings, open gates and immediate priorities |
| [Roadmap](docs/ROADMAP.md) | Ordered technical, adoption and scientific work with exit criteria and stop rules |
| [Experiment register](docs/EXPERIMENTS.md) | E0–E8, source paths, commits/PRs, CI runs and claim boundaries |
| [Interface specification](docs/INTERFACE.md) | Candidate contract, availability, trust boundary and architecture decisions |
| [A3 boundary source audit](docs/A3_BOUNDARIES.md) | Pinned provider paths and targeted regression plan |
| [A4 prospective protocol](docs/A4_PROTOCOL.md) | Frozen six-block application-cost pilot and maintenance evaluation |
| [A4 fixture and original pilot](docs/A4_RESULTS.md) | Frozen fixture pilot and first incomplete external attempt |
| [A4 complete Smallvec results](docs/A4_COMPLETE_RESULTS.md) | Two separate complete campaigns, exact evidence provenance and all paired cost measurements |
| [Task evolution](docs/TASK_EVOLUTION.md) | Two-axis historical local-predicate diagnostic |
| [Projection frontier](docs/PROJECTION_FRONTIER.md) | Nine observation families, joint-task and holdout diagnostics |
| [Independent cases](docs/INDEPENDENT_CASES.md) | CUDA Oxide typed ABI adoption and MLIR extension history |
| [Evolution evidence](docs/EVOLUTION_EVIDENCE.md) | 499-root reconciliation and bounded upstream upgrade inventory |
| [Reproduction and evidence](docs/REPRODUCIBILITY.md) | Exact pins, run procedures, integrity audit and archive limits |
| [A5 independent reproduction packet](docs/A5_REPRODUCTION.md) | Private reviewer protocol, expected evidence and blank acceptance record |
| [Scientific agenda](docs/SCIENCE.md) | Abstract results, novelty questions, literature plan and second-system test |
| [Prior-art screening](docs/PRIOR_ART.md) | C1 comparison matrix, search ledger and negative novelty findings |
| [Review and governance](docs/REVIEW.md) | Human review, policy gates, branch rules and release discipline |
| [Source and run snapshot](docs/source-inventory.json) | Machine-readable source blob and PR provenance |
| [Historical runs](docs/run-inventory.json) | Exact Actions run inventory at the consolidation checkpoint |

The original [central research issue](https://github.com/fraware/rust-semantic-interfaces/issues/2) is the discussion index. This branch is the readable reference, not a release or upstream patch. The private standalone candidate is [review/candidate.patch](review/candidate.patch); its evidence lives in [PR #13](https://github.com/fraware/rust-semantic-interfaces/pull/13), [PR #15](https://github.com/fraware/rust-semantic-interfaces/pull/15) and the [formal model](formal/InterfaceContracts.lean).

## Quick status

- 998/998 root classifications matched on two exact compiler pins across three purposively selected libraries.
- 100/100 compiler unit-test executions passed; one existing Kani end-to-end autoharness regression produced 22 successes, one expected arithmetic-overflow failure and nine reported skip entries in each arm.
- Ten abstract Lean theorems checked; these do not verify Rust or Kani source.
- Native stage-2 Rust construction and selected compiletest passed with both private named regressions: 38 passed, zero failed/ignored, 53 filtered. A2 three-arm stock control passed via corrected replay and fresh CI; A3 targeted boundary closure passed (982 item rows and three-arm diagnostic control). A4 fixture and two full representative six-block Smallvec campaigns passed with raw replay; reviewer overhead acceptance, maintenance benefit and independent human review remain open.
- Human review, application performance acceptance, upstream adoption and scientific novelty remain open.

Read the detailed status before quoting any result. Counts are correlated and refer to different experimental units; never pool them as an overall success rate.

## Repository layout

Exploration: `witnesses/`, `e2/` through `e6h/` (see experiment register for gaps in numbering). Standalone review and integration: `review/`, `integration/`, `verification/`, `bootstrap/`. Formal abstraction: `formal/`. CI recipes: `.github/workflows/` (original branch filters retained; read reproduction instructions). Project-level documentation and durable evidence: `docs/` and `evidence/`.

All work is private AI-assisted research. No merge to main, public contribution, reviewer request or external publication without human review and policy compliance.

See [Responsibility model](docs/RESPONSIBILITY_MODEL.md) for historical traversal, same-owner contextual decisions and bounded placement.

See [Restricted consumers](docs/RESTRICTED_CONSUMERS.md) for executable public local algorithms, placement sensitivity and prospective protocol.

See [Inline-constant information](docs/INLINE_CONST_SEMANTICS.md) for the full classifier and independent typed API prototype.


### P5 causal verification (19 December 2026)

[Runtime-causal Kani helper verification](docs/P5_CAUSAL_EXPOSURE.md) passed [CI 50500916508](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50500916508). Six real Kani proof harnesses passed while the instrumented Kani compiler recorded 37 legacy and 37 stable trait lookup helper invocations. Two independently poisoned helper variants each triggered the expected source-targeted failure in two selected trait-method harnesses. These are execution and fault sensitivity observations, not an all-program correctness proof. The internal project owns technical acceptance under [the internal acceptance protocol](docs/INTERNAL_ACCEPTANCE.md).


P5 independent original-archive replay [passed](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50501522075); 195 artifact ZIPs from 111 terminal runs [preserved and integrity-verified](evidence/verification-report.json). No new compiler API method or public upstream submission.


### P6 negative identifier-resolution case — 19 December 2026

A newly registered real Kani semantic challenge identified a baseline limitation. The original, unchanged Kani compiler at both the November source pin and the proposed December pin rejected qualified trait-method stub attributes naming r#async, reporting that r#async was missing from Alpha and Beta. Both [original attempt 50501829136](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50501829136) and [diagnostic retry 50502101625](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50502101625) failed *before the public-interface refactor was applied*. The retry changed only diagnostic printing. The expected proof outcomes were not altered, and no positive or negative CBMC result was accepted. This is a true unresolved baseline capability gap, not evidence against the already validated P1 refactor. [P6 source, exact errors and stop rule](docs/P6_IDENTIFIER_SEMANTICS.md).


### Raw-identifier name representation (P7, 19 December)

[Original Kani source diagnostics](docs/P7_IDENTIFIER_DIAGNOSIS.md), [CI 50502803132](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50502803132), independently replicated on pinned November and proposed December compilers: the stub requests r#async while the associated-item candidate path renders Alpha::async or Beta::async and the compiler item symbol is async. The original source compares these strings directly and falsely reports missing trait method in the selected P6 case. This is a Kani-side name representation gap, not evidence that an additional Rust compiler public operation is necessary. A separate [P8 correction experiment](https://github.com/fraware/rust-semantic-interfaces/blob/review/p8-raw-name-repair/docs/P8_RAW_NAME_REPAIR.md) preserves the P6 adversarial fixture and expected proof outcomes; its results are not pre-accepted.


### P8 original and public Kani raw-identifier correction

After the P6 stock compiler failures and P7 original source diagnosis, [P8](docs/P8_RAW_NAME_REPAIR.md) passed [CI 50503318826](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50503318826). A small Kani-only spelling matcher reproduced the expected results of the same originally frozen six-case challenge in the corrected legacy original and corrected P1 public-based implementation on each of the pinned November and proposed December compilers: four successful and two deliberately failed proof outcomes per arm (24 records across four arms). This is a task-relative post hoc repair, not a held-out test or new Rust compiler API. An independently implemented raw ZIP verifier is a separate acceptance gate.


### P9 typed public semantic names replace formatted-path lookup

[The full P9 comparison](docs/P9_TYPED_ITEM_NAMES.md), [successful CI 50504149062](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50504149062), directly compared the P8 repaired public formatted-path lookup to a new **typed AssocKind name** lookup on both pinned Rust compilers. Both source variants passed the same six adversarial P6 tasks and eleven upstream Kani P2 verification tasks per compiler pin: 68 correlated verifier observations, 56 successful proofs and 12 deliberately refuted false assertions. The typed-public source Git blob is identical across both compilers, uses zero new provider API methods and removes formatted DefId::name() from the selected trait-member lookup. It is the preferred internal contract for this bounded task. [P8 separate raw-artifact recheck](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50504283187) independently verified all 24 P8 outcomes from the original ZIPs, including eight intentionally failed controls. P9 original ZIPs and independently implemented replay are separate gates.


### Final P9 evidence acceptance, 19 December

The project-owned independent original-artifact verifier passed [direct raw audit 50505922712](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50505922712) and [Git-backed replay 50506073877](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50506073877) with all 68 real Kani proof outcomes and ten negative parser controls each. [Detailed acceptance record](docs/STATUS.md#p9-internal-evidence-acceptance--19-december-2026). The preferred typed-public trait-member observation adds **zero** Rust provider APIs. Earlier P6 baseline failure, P7 source diagnosis and post hoc P8 repair remain distinct archival evidence; no public Rust/Kani submission has been authorized.


### Native-result cross-checks and reusable consumer workflows

[Real Clippy CI 50527487051](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50527487051) and [stock Kani CI 50527492746](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50527492746) independently reparse both native analyzer/verifier output and the kit's output decisions. The separate [16-test native auditor 50527522054](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50527522054) passed. This is verified in-project interoperability, not external adoption or maintenance cost reduction. The private canonical reference now includes CI triggers for the kit, the native consumers and the native checker when their source changes. [P10 record](docs/COMPATIBILITY_KIT_P10_CONSUMERS.md).
