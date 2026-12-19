# P5 — causal exposure and fault sensitivity of modified Kani trait lookups

Private, pre-execution registration, 19 December 2026.

**Problem.** The previous P2 real CBMC successes do not by themselves establish that either of the two refactored Kani trait lookup helpers was executed. This experiment provides direct runtime tracing and two targeted injected-fault controls. Independent acceptance will be assessed within this project; do not describe that as external maintainer review or upstream endorsement.

**Pinned provider.** Original Kani main 9bf41c80c4f6aa222b437f0bcf80d15c632b2867 and resolver source blob f596a18456566af93a404c4fd57d439c5d759a06, Rust nightly 2026-11-23 commit 137d1d49458b73b7b85d2c1599d8730886d65e47, exact Charon, CBMC 6.11.0. All three builds contain the identical two-function P1 public-interface refactor. The only other changes are the explicitly defined instrumentation or mutation in those helper bodies. The old retained-constant Rust API candidate remains frozen.

**Arm A — trace:** Insert unique runtime stderr markers into each changed helper, conditional on seven task-relevant member spellings. Run six frozen pre-existing Kani proof harnesses: same_trait_foo, same_trait_bar, other_trait_bar, supertrait, subtrait, method_generics. Require all six actual Kani/CBMC positive proof outcomes to pass and both changed functions to have at least one trace observation. The record includes counts by selected case.

**Arm B — stable fault:** Make the public-based stable helper panic with exact marker P5_POISON_STABLE_BAR only for a bar lookup. Run the fixed same_trait_bar and other_trait_bar harnesses. Require nonzero execution and the correct injected marker in each log. This is a causal sensitivity control, not a valid CBMC counterexample.

**Arm C — legacy fault:** Make the legacy wrapper panic with marker P5_POISON_LEGACY_BAR for the same bar lookup; run identical two harnesses. Require nonzero execution and exact marker in both logs.

Source identity, changed paths, distinct compiler binaries, harness choice and outcome parser all have negative controls. Failure to see a marker is not a proof of lack of use globally: it is a defined failure to establish causal exposure on this corpus. Preserve that result and define a separate motivated experiment if warranted. No after-the-fact corpus substitution.

Successful P5 results would support the narrow claim that these real pinned proof harnesses reached and depended on the edited resolver functions. They would not establish correct identifier resolution for all Rust programs, proof of compiler soundness, cost reduction, full consumer autonomy or maintainer acceptance. No public comment, upstream PR or main-branch change is authorized.
