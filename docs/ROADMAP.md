# Execution roadmap and decision gates

As of 15 December 2026. Priorities below supersede open-ended expansion of experimental APIs. P0 means immediately blocking technical closure; P1 adoption/review; P2 scientific differentiation. Work is evidence-driven, not a promise of future delivery. No new PR solely to increase volume. Each gate must have a pinned revision, raw evidence, explicit falsification condition and human review status.

## Track A — finish one technical contribution

**17 December checkpoint:** A0 historical inventory refresh passed (91 ZIPs, 52 completed runs, zero pending/expired/empty; 50053699385). Earlier source and observation audit passed (49529100675). A1 remains open: reporting-only rerun 50053602782. A2 prospective three-arm control is queued at checkpoint (PR #20, run 50054521933). No additional API work is authorized by this roadmap. Append both new runs to the historical archive inventory after terminal provenance verification.

| Gate | Priority / dependency | Exact deliverable and acceptance | Failure/stop rule |
|---|---|---|---|
| A0 evidence consolidation | P0 now | One reference branch containing both source families, Git-backed archive of available historical artifacts, manifest and verifier; inventory all completed, missing, expired and pending runs. Compare source blobs to pinned tree snapshots. | No claim of full preservation if any artifact fails verification; list omissions. |
| A1 native integration (E7e) | P0 existing run | Corrected 49520289393 completed native construction and reported 38 passed, 0 failed, 0 ignored, 53 filtered; overall failure was the named-row checker. Rerun with pinned upstream `rust.verbose-tests = true` (41d9ad60752d510ca2c69bb7ea5027495f3b39b9); no candidate/test-scope change. Require in-tree stage-2 rustc version/hash, successful native compiletest for the rustc_public directory, both new regressions explicitly pass; report ignored tests. | If infrastructure failure, document exact blocker; fix once if justified or move to provisioned runner only with explicit resource/cost approval. No weakening tests or claiming full Rust suite. |
| A2 stock control | P0 after A0; independent of A1 | Three arms: stock native toolchain + original Kani, patched library + original Kani, patched library + migrated Kani. Same pinned workspace and workload locks, build/sysroot provenance, CBMC version, flags, target and fixture. Require same selected/skipped harness identities/reasons, per-harness success/failure category and expected overflow control. No panic/ICE; exit 1 alone insufficient. | If mismatch, isolate stock vs patched vs migrated causal path before further adoption; record all outputs. |
| A3 boundary and regression closure | P0 after A2 | Audit missing/uncomputed lists, trivial constants, intrinsic placeholders, owners, cross-crate and session assumptions. Test only relevant feasible cases; document unreachable states separately. Extend to existing autoharness const-eval regression and targeted native tests; no altered expectations. | Stop expansion once specified gap resolved; any unexplained semantic or coverage regression blocks proposal. |
| A4 application cost and maintenance benefit | P1 after A2 | Pre-register workload selection, exact matched three arms, process-level timing and resource metrics (wall time, CPU, peak RSS), cold/warm separated, repetitions and uncertainty, coverage comparison. Agree acceptable overhead with downstream reviewer before interpreting results; report absolute and relative times, no microbenchmark extrapolation. Measure removed internal call sites and remaining dependencies; assess upgrade burden across actual compiler changes. | If no meaningful maintenance benefit or unacceptable cost, reconsider candidate or stop. No prespecified numeric budget invented here. |
| A5 private human review package | P1 after A1–A3 | One independently understandable minimal patch, native regression, reproducer, known failure/limitation ledger, stock-control data, version pins and artifact hashes. A human reproduces core observations from a clean environment and records exact results. | Internal AI audit is not independent review. Hold merge until explicit human authorization. |

## Track B — adoption and ecosystem utility

B1 (parallel with A): researcher personally verifies the source-level mechanism, reads current Rust and Kani contribution policies, determines whether this scope fits maintainers' actual priorities. No generated public comments/PR bodies or reviewer requests. Human-authored outreach only after policy review. Confirm non-criticality and prospective reviewer agreement where applicable.

B2 (after A5 and B1): independently authored or explicitly policy-eligible contribution, maintainer-approved placement/availability contract and test scope, honest disclosure. No public patch if eligibility or willingness uncertain. Record reviewer feedback and rationale; revise only on evidence.

B3 (after acceptance): actual downstream use. Track adoption commit/versions, remaining rustc_private call sites, compatibility failures across upgrades and actual developer experience. If no demand, no insistence on upstream acceptance; publish private lessons or independently authored scientific analysis as appropriate. Ecosystem decentralization is not established by one accepted accessor.

## Track C — scientific contribution

C1 (parallel, P1): systematic literature review with reproducible search terms, inclusion/exclusion, bibliography and comparison matrix. Cover observational equivalence, abstraction/abstract interpretation, information-flow, contracts, compositional verification, interface evolution, query complexity and compiler tooling. Separate known results from conjectures. Exit: precise gap or explicit finding that current formalization is standard.

C2 (P2 after C1): formalize a task-relative family of query/procedure contracts (representation, availability, transition, assurance, resource and evolution). State a nontrivial theorem or counterexample that addresses gap; define observation and admissible implementations, quantify assumptions, check Lean proof and axiom closure; test negative controls. Reject trivial answer-encoding or always-inconclusive solutions using coverage/cost constraints.

C3 (P2 after C2): choose a second independent system based on real downstream use and comparable constraints, not superficial analogy. Pre-register measurement protocol, independently reproduce one useful contract violation and test a minimal correction. Include external validity and alternative explanations.

C4 (P2 after C1–C3): paper with calibrated novelty claim, reproducibility packet, empirical limitations and formal scope; independent feedback. If novelty fails, position as an engineering case study rather than inflate claims.

## Operating discipline

At each checkpoint: update STATUS and experiment register, archive raw outputs (including failures) and SHA-256, record exact commit and compiler pin, compare with acceptance criteria, preserve reproducibility commands, list open gaps, avoid merge/upstream write without explicit approval. Separate private working branch from any public contribution. The project is complete only at the claimed outcome level; technical feasibility, accepted adoption and original science are different gates.

17 December A2 follow-up: initial run 50054521933 completed three arms; raw log audit matches all identities, skip reasons, outcomes and overflow control. Overall failure due to table separators being interpreted as rows. Corrected checker, negative controls and immutable artifact replay in PR #20 at fe330df93cc20e9446a760fe2904aad39385efaa. Do not mark A2 closed before replay passes. No changes to candidate or acceptance criterion.
