# C1 — Finite projection frontier and joint-task audit

## Experiment and scope

[PR #27](https://github.com/fraware/rust-semantic-interfaces/pull/27), revision 317ba3512c173ee785a67bc23163196aa1464b6b, [run 50108793366](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50108793366): both exact Rust pins passed. Same current Kani worklist contexts as TASK_EVOLUTION.md, with 1,015 November and 995 December real-library visits, plus six designed fixture visits per pin. Nine observation families frozen before execution. Derive descriptors from candidate retained lists, using existing internal operations for raw and substituted argument flags and inline-const distinction. Verify contextual decoder reproduces current local predicate at every visit, alongside original/migrated current root and exact list comparisons. No new API, no implementation verification or generalization claim.

For a fixed finite multiset of visited contexts, group observations by the exact descriptor key, and count mixed-answer fibers. Minimum sample errors for a deterministic Boolean decoder of the key alone are the sum of minority counts per fiber. Opposite-answer pair counts count occurrences (including correlated/repeated visits), not independent samples or distinct owners. No arbitrary external side inputs, owner identity or version supplied to decoder; each pin analyzed separately. Ordered masks retain order but collapse non-unevaluated operands to zero. Raw and contextual descriptor values encode parameter existence, not full type structure. Computing contextual descriptors requires internal substitution and def-kind operations; their output size does not measure provider work, runtime or adaptation cost.

| Observation family | Old-task minimum errors, real | New-task minimum errors, real | New mixed fibers, real | New opposite-answer pairs, Nov / Dec |
|---|---:|---:|---:|---:|
| old bit | 0 | 52 | 1 | 49920 / 48880 |
| nonempty | 3 | 55 | 1 | 19855 / 19855 |
| length | 3 | 48 | 6 | 2352 / 2352 |
| old bit + length | 0 | 45 | 5 | 2310 / 2310 |
| ordered unevaluated mask | 0 | 38 | 3 | 1992 / 1992 |
| raw parameter flags | 0 | 31 | 2 | 1009 / 1009 |
| raw flags + inline distinction | 0 | 31 | 2 | 1009 / 1009 |
| substituted flags | 0 | 0 | 0 | 0 / 0 |
| substituted flags + inline distinction | 0 | 0 | 0 | 0 / 0 |

All minimum errors and mixed-fiber counts identical on the two pins in pooled real sample. Fixture: substituted flags and contextual flags each have one old-task mixed fiber and one minimum old-task error, zero new-task errors. Raw flags alone have one old-task error and zero new-task errors on fixture, despite failing new task on real data. No universal conclusions from any zero.

Native artifact 17142855870 (40564 bytes, SHA-256 c257d2f1e8aabb6a61caca5ef24de350dede82de6c0d987c939caaf7394d45f5); December 17141119965 (40379 bytes, SHA-256 b76424fb150b7d7655a4d335372ca9850dcb1475d867092297bbb73e3a50080f). Full reports include witnesses, per-library counts, all observations.

## Secondary replay: joint answer vector and exact-key transfer

[Run 50109363210](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50109363210), revision 629fc4a95f19955e26e081fcfbbc9bea8cd28078, passed exact digest/CRC checks and reproduced both original projection reports. Retrospective secondary analysis additionally considers three combinations and joint historical/current answer vectors, with minimum errors = sum over fibers of size minus largest joint-answer multiplicity. It also reports exact-key lookup on held-out libraries/fixture and across pins, with separate wrong-unique, correct-unique, unseen and ambiguous training keys. These are descriptive diagnostics using existing correlated contexts; not a trained classifier, prospective benchmark or evidence of generalization to unknown client changes.

| Family | Minimum joint errors, real | Minimum joint errors, real + fixture |
|---|---:|---:|
| old bit | 52 | 54 |
| nonempty | 55 | 59 |
| length | 48 | 52 |
| old bit + length | 45 | 47 |
| ordered unevaluated mask | 38 | 42 |
| raw parameter flags | 31 | 33 |
| raw flags + inline | 31 | 32 |
| substituted flags | 0 | 3 |
| contextual flags + inline | 0 | 1 |
| raw + contextual | 0 | 1 |
| old bit + substituted flags | 0 | 1 |
| old bit + contextual flags | 0 | 0 |

Both pins identical counts. When using substituted flags, real-trained exact-key lookup on the six fixture contexts yields 2 correct unique, 2 wrong unique, 2 unseen, 0 ambiguous. Contextual flags plus inline gives 1 correct and 5 unseen, as does old bit + contextual. The zero joint errors of the latter is expected by construction (current decoder checked, old bit explicit); it says nothing about future tasks or comparative cost. Raw + contextual flags still lose a distinction in the old task. Full replay artifact 17140089699 (5797 bytes, SHA-256 387eb641797db60ec159ee35cd309584918960c277b93e2f524f6ed3ce052d05) contains pooled, holdout and cross-pin diagnostics/witnesses; no generalization estimate.

## Decision

These results empirically separate compact task answers, coarse producer observations, contextual computations and richer reusable observations. An output with fewer fields can require more semantic work behind the boundary, and a descriptor that happens to suffice in current library data can fail with additional contexts. This strengthens the argument for explicit task families, side inputs, and provider computation costs. The mathematical collision/factorization principle and sample optimum are established, not new results. C1 remains open: future task-change holdouts, admissible client language, explicit cost/repair model and competing baselines. Do not equate finite-corpus zero error with contractual sufficiency or start redundant formal proofs.
