# P5 — causal exposure and fault sensitivity of modified Kani trait lookups

Private, pre-execution registration, 19 December 2026.

**Problem.** The previous P2 real CBMC successes do not by themselves establish that either of the two refactored Kani trait lookup helpers was executed. This experiment provides direct runtime tracing and two targeted injected-fault controls. Independent acceptance will be assessed within this project; do not describe that as external maintainer review or upstream endorsement.

**Pinned provider.** Original Kani main 9bf41c80c4f6aa222b437f0bcf80d15c632b2867 and resolver source blob f596a18456566af93a404c4fd57d439c5d759a06, Rust nightly 2026-11-23 commit 137d1d49458b73b7b85d2c1599d8730886d65e47, exact Charon, CBMC 6.11.0. All three builds contain the identical two-function P1 public-interface refactor. The only other changes are the explicitly defined instrumentation or mutation in those helper bodies. The old retained-constant Rust API candidate remains frozen.

**Arm A — trace:** Insert unique runtime stderr markers into each changed helper, conditional on seven task-relevant member spellings. Run six frozen pre-existing Kani proof harnesses: same_trait_foo, same_trait_bar, other_trait_bar, supertrait, subtrait, method_generics. Require all six actual Kani/CBMC positive proof outcomes to pass and both changed functions to have at least one trace observation. The record includes counts by selected case.

**Arm B — stable fault:** Make the public-based stable helper panic with exact marker P5_POISON_STABLE_BAR only for a bar lookup. Run the fixed same_trait_bar and other_trait_bar harnesses. Require nonzero execution and the correct injected marker in each log. This is a causal sensitivity control, not a valid CBMC counterexample.

**Arm C — legacy fault:** Make the legacy wrapper panic with marker P5_POISON_LEGACY_BAR for the same bar lookup; run identical two harnesses. Require nonzero execution and exact marker in both logs.

Source identity, changed paths, distinct compiler binaries, harness choice and outcome parser all have negative controls. Failure to see a marker is not a proof of lack of use globally: it is a defined failure to establish causal exposure on this corpus. Preserve that result and define a separate motivated experiment if warranted. No after-the-fact corpus substitution.

Successful P5 results would support the narrow claim that these real pinned proof harnesses reached and depended on the edited resolver functions. They would not establish correct identifier resolution for all Rust programs, proof of compiler soundness, cost reduction, full consumer autonomy or maintainer acceptance. No public comment, upstream PR or main-branch change is authorized.


## Executed result — 19 December 2026

**Passed:** [CI run 50500916508](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50500916508), job 155823847725, at frozen experiment commit bc9aa83e0847ce97f7db1afb96699e2a46b23d4a. Eight exact-transform mutation tests and ten causal-evidence acceptance mutation tests passed. The pinned Kani source was used with its original Rust compiler and CBMC installation.

**Direct runtime exposure.** The trace-only compiler build generated source blob 1a5be9bccd8dcfb72c885ecc969d142b94264f59. All six registered Kani proof harnesses completed successful verification. Its log records 37 calls of the legacy trait lookup and 37 calls of the public-based stable lookup, distributed as follows:

| Harness | Legacy calls | Stable calls |
|---|---:|---:|
| same_trait_foo | 7 | 7 |
| same_trait_bar | 7 | 7 |
| other_trait_bar | 7 | 7 |
| supertrait | 5 | 5 |
| subtrait | 5 | 5 |
| method_generics | 6 | 6 |
| **Total** | **37** | **37** |

These calls are coupled: the migrated legacy helper delegates to the stable helper. Do not treat 74 printed call records as 74 independent task executions.

**Two deliberate causal controls.** Stable-helper fault source blob 8596ef519386b0182d37566ffe15d07c7b818f78 caused both same_trait_bar and other_trait_bar harnesses to exit 1 with unique P5_POISON_STABLE_BAR marker. Legacy-helper fault source blob 5ca83be233a350b65cf928a8d199a3a7a8e5faa2 caused the same two fixed harnesses to exit 1 with P5_POISON_LEGACY_BAR. These are source-targeted compiler failures, not CBMC counterexamples or passing proof claims.

The three built Kani compiler executable SHA-256 digests were distinct: trace 31be4e2e0d314b2e17c196fad986677227d5520d8ae296ad53a6604f12c01950; stable-fault 5daf52329989f8b26b02c6cc55cc20968981e12e7d96ca5c6f1ec027e1691035; legacy-fault b5bce190679e9e0d778df4aa2e2895077db5adf8d3acd2cab08d85e137a8e72f.

**Raw evidence:** original GitHub Actions artifact 17315087146, advertised SHA-256 b6fc8ccbce1d2545c50a0f0e44c4fb156049a0685529dab0a5200abe64a0348a, size 29,530 bytes. Preservation and an independent raw-log reparse are separate steps. No upstream or public action occurred.

**Interpretation:** P5 closes the *actual helper reachability* concern for the six registered real Kani test tasks, with fault-based evidence that both edited functions participate in two selected trait-method runs. It does not show that every P2/P4 harness traverses both functions, that associated-item identification is correct for all Rust programs, or that a third party independently reviewed the result. The public compiler API count remains unchanged (zero additions).


### Independent archived-P5 replay — 19 December 2026

The project's separate raw-artifact verifier [CI 50501522075](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50501522075) passed after the durable [archive refresh 50501356529](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50501356529) stored the original P5 ZIP. Its six independent parser mutation tests passed. It re-read source transform Git blobs, compiler binary SHA-256 records, the exact source/harness identities, real per-harness verifier logs, 37 stable and 37 legacy runtime calls, and all four targeted fault-triggered failures from the original immutable ZIP (artifact 17315087146, ZIP SHA-256 b6fc8ccbce1d2545c50a0f0e44c4fb156049a0685529dab0a5200abe64a0348a). The result is an independent project-owned checker, not a second experimental execution or third-party endorsement. [Original replay script](../evidence/p5_raw_audit.py) and [raw replay CI artifact](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50501522075) are preserved.
