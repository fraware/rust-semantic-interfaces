# Status — 17 December 2026

At the checkpoint before consolidation, 17 PRs were open and draft, none merged; main was 4993317e979c2e633c5e0cca89cd611a62312e50. The consolidated snapshot preserves those branches and does not change main. See source-inventory.json and run-inventory.json.

| Gate | State | Evidence |
|---|---|---|
| E1–E4b witness and scope | Tested; negative E4 preserved | PRs #1,#3–5 |
| E5–E6h candidate alternatives | Tested, availability correction established in sample | #6–12 |
| E7a standalone eager candidate | Both pins passed | #13; 998 classifications, 2010 operand comparisons, 16 boundary cases |
| E7b actual integration | Focused tests passed | #14; 12 selected native test executions, 8 targeted cases, 22 in-tree Kani differential comparisons |
| E7c complete compiler unit suite | Passed | #15; 50 per arm (49 upstream plus one private), no ignored/filtered |
| E7d selected full verification | Passed | #15; each 23 harnesses, 22 successes, one expected overflow failure, nine skip entries |
| E7e native stage-2 bootstrap | PASSED — named private regressions and selected native suite | [50053602782](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50053602782) passed: 38 passed, 0 failed/ignored, 53 filtered; both private regressions explicitly ok; earlier history and terse-checker failures preserved |
| E7f evidence preservation | Historical inventory complete | [50053699385](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50053699385) passed; 91 ZIPs, 52 completed historical runs, zero pending/expired/empty in this inventory |
| E8 abstraction | Ten named theorems checked on Lean 4.34.1 | #18; no sorryAx/nonstandard axioms in audited closure |
| A2 stock unmodified control | PASSED — verified replay and fresh CI rerun | [PR #20](https://github.com/fraware/rust-semantic-interfaces/pull/20), run 50054521933 failed at table parser, all three raw arms match 23 selected, 9 skip reasons, 22 successes and buggy_add overflow; fix fe330df93cc20e9446a760fe2904aad39385efaa; replay [50057126370](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50057126370) passed, fresh rerun [50057126175](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50057126175) passed |
| A3 boundary and regression closure | PASSED — corrected both-pin boundary suite and three-arm const-error control | [PR #21](https://github.com/fraware/rust-semantic-interfaces/pull/21), [run 50059899333](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50059899333), [source audit](A3_BOUNDARIES.md); source change 7d1f0a94 removes fake intrinsic MIR, correction 13a69698, [rerun 50060987131](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50060987131) |
| A4 application cost and maintenance | Six-block pilot and stock feasibility executing; historical worklist reconciliation passed | [PR #22](https://github.com/fraware/rust-semantic-interfaces/pull/22), [50062774771](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50062774771); [evolution evidence](EVOLUTION_EVIDENCE.md), [PR #23](https://github.com/fraware/rust-semantic-interfaces/pull/23); acceptance budget unagreed |
| Independent review, upstream adoption | OPEN | Roadmap A/B |
| C1 prior-art screening | First pass documented; gate open | [26-entry comparison matrix](PRIOR_ART.md), 40 search terms, negative novelty findings and next research hypothesis |
| Novel scientific theorem and second-system validation | OPEN | Roadmap C |

## Most consequential findings

1. Trait-only and local-clause observations omit relevant obligations. Clause satisfaction is not equivalent to compilation success.
2. Required constants may survive optimization after operand use disappears from the public traversal. E4's source-level prediction failed on four of nine cases; E4b identified optimization/export sensitivity, not a compiler bug.
3. E6f real workload: 499 roots, 1015 original visits, 599 empty lists, 1380/1430 operands demanded, maximum list 12. Public executable-body policy caused 18 additional conservative skips. Original-only fallback restored 499/499; corrected metadata availability restored 499/499 without that extraction fallback. All 20 observed intrinsic exclusion visits had empty internal lists, not a universal rule.
4. Trivial constants must remain excluded: pinned CTFE/promoted MIR providers have debug assertions. Narrowed availability preserves this, and both metadata accessors passed direct boundary checks. Eager is the minimal review baseline, not proven faster than lazy.
5. Native and December E7a original/migrated classifications match, but native visited 1015 bodies vs 995 in December; both demanded 1380/1430 operands. A3 confirms Rust 7d1f0a94 availability transition; archived E7a reconciliation matches all 499 root identities and zero per-root visit/empty residual after subtracting intrinsic exclusion deltas. This is aggregate mechanism evidence, not isolated causal intervention.
6. Actual Kani compiler and CBMC regression passed, with both arms sharing the modified interface library. The stock unmodified control matches the two patched arms on the selected workload by artifact replay and fresh CI execution. The sysroot builder does not internally enforce locked resolution.
7. Lean establishes abstract conditional results, not verified compiler semantics.

## Consolidation checkpoint

Reference branch preserves all 122 non-README source blobs and original file modes; README intentionally replaced. Archive commit `cdb28a50201e4969e5a66a5d21b1e1cfa16ef318` contains 90 original ZIPs (1,112,145 bytes). All 51 completed historical runs are represented, zero expired or missing listed artifacts; corrected bootstrap is the only pending historical run. This covers uploaded artifacts, not every unarchived CI job log. Fresh-checkout audit [49529100675](https://github.com/fraware/rust-semantic-interfaces/actions/runs/49529100675) passed at fd8c7625288e8a90eb1a73f2639cd8bd8068d737: 90 ZIPs, 122 unchanged source files, 33 relative links, 31 prior local digests, selected E1–E8 raw observations and formal source hash. The exact JSON report is committed at [evidence/audits/49529100675.json](../evidence/audits/49529100675.json). Refresh [50053699385](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50053699385) passed at archive commit `89c91c99e9c3d8a319173762b300e5a0044923ab`: 91 ZIPs from all 52 terminal historical runs, zero pending/expired/empty; bootstrap artifact 16873181126 is now archived and digest verified. The historical inventory is complete. New A1/A2 runs are tracked separately below until terminal, then append and archive their provenance. The earlier fresh-checkout observation audit predates the refresh.

## Prioritized next decision

Corrected bootstrap produced a successful build and aggregate suite result; individual regression identities remain unestablished. Reporting-only rerun is requested by commit 41d9ad60752d510ca2c69bb7ea5027495f3b39b9 on PR #16. Archive refresh passed. A1 rerun 50053602782 passed; A2 initial experiment 50054521933 completed all arms, failed only at parser; corrected replay 50057126370 passed, fresh rerun 50057126175 passed. A3 initial run 50059899333 terminal failure preserved; corrected run 50060987131 passed. Initial A2 ZIP archived by 50057220886 (53 completed runs, 92 ZIPs); replay artifact added to inventory for next refresh. C1 first-pass screening in PRIOR_ART.md. A2 gate satisfied; evaluate A3 against original gate; A1 passed. A4 draft protocol recorded; consolidate a human review packet and verify upstream policy/need before any publication. In parallel, literature comparison before expanding formal abstractions. Further synthetic tests are warranted only to address a named gate. See ROADMAP.md for precise acceptance criteria.

## Claim discipline

CI success, raw log verification, formal proof, fresh reproduction, and external review are separate evidence types. Repeated runs share fixtures and compiler conversion machinery; counts are not statistically independent. All timings to date are warm microbenchmark or equal-root aggregates, not application-level slowdown. No complete Rust suite, whole Kani regression suite, general migration correctness, ecosystem impact or scientific novelty established.

Latest verified archive refresh [50058316893](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50058316893): 93 ZIPs, 54 terminal runs, zero pending/expired/empty within inventory. Fresh A2 terminal run appended to inventory; its archive refresh pending at checkpoint.

Archive refresh [50060523832](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50060523832) passed; fresh A2 artifact now preserved. Initial A3 native job passed, December coverage assertion failed because no eligible placeholder body was observed. Source change 7d1f0a94 isolated; corrected version-specific prediction committed, rerun queued. A3 remains open, initial const-error job still executing.

A1 terminal success: run 50053602782 completed with both private named tests ok, 38 selected passes, zero failures/ignored, 53 filtered; build 37m48s. A1 gate passed. Archive inventory now includes this run, archive refresh pending. This is native selected-suite evidence, not the entire compiler test suite.

Latest checkpoint: archive 50061429124 passed (95 ZIPs/56 completed historical runs). A3 corrected run passed all jobs; 982 item rows, 178/211 vs 0/216 intrinsic availability, no uncomputed observations, three-arm E0080 control replicated. Original failure retained. A4 pilot executing (50062774771); historical per-root reconciliation and 91-run inventory passed (50063066160), upstream classification executing (50063543066). A1–A3 selected gates closed, no performance claim or independent human review. Initial and corrected A3 and completed evolution run appended to archive inventory; refresh pending.
