# Scientific agenda

## Established abstract results

See [InterfaceContracts.lean](../formal/InterfaceContracts.lean). Ten checked statements: a Prop query factors through observation iff constant on fibers; a collision refutes exact readout; partial observation plus exact available readout yields equality under conservative true policy iff unavailable states already classify true; preservation of positive skips; unavailable-negative changes decision; fallback equality; empty/unavailable collapse counterexample; bounded deterministic worklist equivalence given same initial full state, shared transitions/budget and local equality along original trace; lazy <= eager iff k*q <= (n-k)*p under additive shared costs; full scan additional n*q. Exact proof assumptions in source. No proof of compiler source. Lean axioms audited, standard elementary factorization criterion not novel.

## Unification candidate (not proved)

A task-relative contract over a family of downstream procedures should specify observation equivalence, availability/coverage, admissible composition/transitions, assurance level and trust assumptions, cost budgets, and version correspondence. A query-correct observation is insufficient if availability removes useful cases, transitions differ, or cost exceeds a task budget. Avoid vacuous sufficient answers (encoding all answers, always returning unknown) by specifying allowed observations, coverage and resource constraints.

Assurance distinction: solver success, codegen acceptance, verification classification and execution property are not interchangeable. Formal equivalence in an abstraction does not imply implementation correspondence. Evolution: formulate version mappings and invalidation/transport obligations, then test on actual changes. Institutional independence is an empirical claim requiring adoption and maintenance data, not a theorem following from factorization.

## Prior-art protocol (open)

[17 December first-pass screening and comparison matrix](PRIOR_ART.md) records 26 comparison entries, 40 exact search queries, limitations and negative novelty findings. Static observation sufficiency is query determinacy; fixed minimum-cost selection and even compositional boundary summaries have close prior art. Restrict future investigation to a defensible evolving producer/consumer problem and explicitly compare established methods. No new theorem or second-system commitment yet.

Search and record date, exact terms, databases and inclusion criteria. Compare observational equivalence, quotient/factorization, abstract interpretation and Galois connections, full abstraction, assume-guarantee reasoning, behavioral interfaces, modular verification, compositionality, information/communication complexity, evolving compiler APIs, StableMIR and formal compiler specifications. For every paper: result, assumptions, difference from our claim, candidate test or implication. Starting names are literature-search topics, not a verified bibliography. Do not assert novelty until checked. Seek a substantive theorem or empirically falsifiable principle under constrained interface design, rather than a collection of standard lemmas.

## Empirical external validity

Current corpus purposive; synthetic early-match cases deliberately stress overhead; real cases share libraries and roots; compiler conversions shared; same patched library in original/migrated pipeline. Treat failed source predictions and extra skip decisions as informative counterexamples. Second-system choice must be driven by genuine downstream demand, reproducible tests and different semantic substrate. A negative result that rejects proposed generality is valuable. See Track C in ROADMAP.md.

## First concrete provider-evolution anchor (17 December)

[A3 audit](A3_BOUNDARIES.md) identifies Rust 7d1f0a94: must-override intrinsic bodies were removed from local MIR keys and exported metadata. Native placeholder coverage passed, December initial coverage prediction failed. This directly motivates version-relative task contracts with explicit availability: equal static observation type does not imply equal metadata availability. The correct comparison is reference fidelity at each version, not equality across versions after a deliberate semantic change. A3 corrected prediction is prospective; no maintenance benefit or novel theorem claimed. Investigate actual worklist visit reconciliation and adaptation burden under A4/C1; do not infer savings from one unchanged patch.

A3/C1 follow-up: exact provider transition confirmed (178 shared printed intrinsic paths change available to unavailable); archived E7a joined all 499 root paths and reconciled 20 fewer visits/empty lists with intrinsic-count changes per root, no changed decisions or operand counts. This is a useful real version-relative contract example with exact evidence, not evidence of repair avoidance or scientific novelty. The same migration still depends on raw availability/worklist traversal. Bounded historical Kani upgrade inventory and classification protocol in EVOLUTION_EVIDENCE.md; continue C1 adjacent-literature comparison and identify actual repair mechanisms before C2.

New C1 experiment [TASK_EVOLUTION.md](TASK_EVOLUTION.md) crosses two pinned producer versions with historical/current local predicates on current worklist contexts. It tests loss under a hypothetical old Boolean-only export, not whole historic client compatibility or new determinacy theorem. PR #25, run 50098854596, prospective. Literature follow-up reinforces existing version-rewriting/consistency/optimization baselines; no original theorem established.

C1 task-evolution experiment passed: hypothetical old Boolean-only projection loses newer local decisions on genuine observed contexts (52 old-false/new-true visits per pin across arrayvec and smallvec; null result num-traits). Current retained-operand projection reproduces newer local classifier with existing internal side inputs at all 2022 observed visits. Evidence supports a narrow reusability argument, not minimality, sufficiency without side inputs, independence of whole clients, or novel determinacy theory. See TASK_EVOLUTION.md.
