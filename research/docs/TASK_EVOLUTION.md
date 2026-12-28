# C1 — Task evolution and independent innovation (prospective diagnostic)

## A concrete two-axis historical case

Provider change: Rust 7d1f0a94 removed fake intrinsic MIR, with the observed 178 available-to-unavailable shared printed paths and 499-root reconciliation documented in [EVOLUTION_EVIDENCE.md](EVOLUTION_EVIDENCE.md). Consumer change: Kani [#4820](https://github.com/model-checking/kani/pull/4820) introduced a const-parameter local predicate; [#4981](https://github.com/model-checking/kani/pull/4981) changed it to detect substitution-dependent type/const blocks and extended the worklist. [#4826](https://github.com/model-checking/kani/issues/4826) records concrete failure shapes. These are independently documented changes in different systems, not artificially injected failures. [#4848](https://github.com/model-checking/kani/pull/4848) is an additional retained provider-selection dependency, not an avoided repair.

The question is whether an interface sufficient for the old consumer decision preserves enough semantic structure to implement the later decision. Minimum task-specific export is not automatically suitable for a changing task family.

Let D_v be the visited owner/argument contexts on provider version v under the *current* client traversal. H_v(d) is the old local predicate extracted from September source (const parameter in raw unevaluated arguments). N_v(d) is the November local predicate on the current substituted arguments and const-block kind. O_v(d) is the candidate retained operand sequence with explicit availability; other existing internal type/definition/substitution operations are treated as side inputs. If H_v(d)=H_v(e) and N_v(d)≠N_v(e), no decoder of the single old bit alone implements N_v on that domain. This is ordinary functional dependence / determinacy, not a new theorem. It does not rule out a decoder with other side observations or prove the operand list alone determines N_v.

## Experiment frozen before results

[PR #25](https://github.com/fraware/rust-semantic-interfaces/pull/25), revision d2b0b16cd138b7dfdb25e4454cb653cdffb7ea62, [run 50098854596](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50098854596). Both exact Rust pins. Reuse E7a locked library sample (499 roots, arrayvec/smallvec/num-traits) and designed fixture with clean type-generic, type guard, const guard, type forwarding, concrete forwarding, mixed guard. September source commit 783e7f7d1995103b9b0e3f1cb9c2a24be81f750b, blob 7ba57d2adf71920671d1d0e854bd468004573fa2; extract exact local helper and predicate, adapt only historical GenericArgsRef alias to GenericArgs. November source as pinned E7a, with existing December TyKind adaptation. Keep whole current worklist and its current substitution context, log every visit's old bit, new bit, owner path, printed generic arguments and operand count; assert candidate list projection and current local predicate equality at each visit, and original/migrated current root classifications. Report 2×2 counts per crate and pin, and concrete witnesses for old-bit collisions. Designed fixture must include same old false with both new true and false, no requirement that real libraries exhibit collision; preserve null results. No synthetic timing. No API change.

Limitations: retrospective transplant of *local* predicate into current traversal, not complete historical Kani executable or proof of historical binary compatibility. Selection of visited contexts depends on current traversal and early stopping. Printed paths/args are observations, not certified cross-version identity. A Boolean-only export is a hypothetical design comparator, never an upstream API. An observed collision is sufficient to refute that narrow decoder, not a global impossibility for all interfaces. Shared compiler conversion still trusted. Real client evolution could demand additional observations and the candidate still has internal dependencies. The current task-reference answer may legitimately change, so do not insist on equality across client revisions.

## Scientific decision boundary

This diagnostic can motivate a longitudinal empirical study of reusable observations vs task-specific answers. To establish a nontrivial scientific result, define a restricted family of admissible future client programs and allowed adaptations before evaluation; compare constrained rewriting, schema mapping, strong preservation and multistage selection; quantify coverage, provider adaptation burden, client repair and runtime separately. Require held-out real producer/consumer changes and an independently supported second case. If the proposed result reduces to determinacy or known refinement/optimization, classify as engineering evidence. Do not start a new Lean theorem solely to restate the collision lemma already checked in E8. C1 remains open, C2 gated.

## Terminal outcome

Both jobs of [50098854596](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50098854596) passed. Native job 154464753989, December job 154464753132. Each pin ran 499 library roots plus six fixture roots; current original/migrated root decisions and profiled/unprofiled current decisions matched. Each recorded visit asserts exact candidate operand-list projection and current local predicate equality with the internal reference. 1,015 + 995 real-library visits, plus 6 + 6 fixture visits: 2,022 correlated observations, not independent samples.

| Pin | Corpus | Roots | Visits | Old false/new false | Old false/new true | Old true/new false | Old true/new true |
|---|---|---:|---:|---:|---:|---:|---:|
| Nov 23 | fixture | 6 | 6 | 2 | 2 | 0 | 2 |
| Nov 23 | arrayvec | 160 | 265 | 211 | 51 | 0 | 3 |
| Nov 23 | smallvec | 113 | 428 | 427 | 1 | 0 | 0 |
| Nov 23 | num_traits | 226 | 322 | 322 | 0 | 0 | 0 |
| Dec 14 | fixture | 6 | 6 | 2 | 2 | 0 | 2 |
| Dec 14 | arrayvec | 160 | 259 | 205 | 51 | 0 | 3 |
| Dec 14 | smallvec | 113 | 414 | 413 | 1 | 0 | 0 |
| Dec 14 | num_traits | 226 | 322 | 322 | 0 | 0 | 0 |

Exact printed witness pairs on both pins: fixture clean [T/#0] (false,false,0 operands) and type_guard [T/#0] (false,true,1); arrayvec_impl::ArrayVecImpl::as_slice [Self/#0] (false,false,2) and arrayvec_impl::ArrayVecImpl::truncate [arrayvec::ArrayVec<T/#0, CAP/#1>] (false,true,2); smallvec <alloc::vec::Vec<T> as ExtendFromSlice<T>>::extend_from_slice [T/#0] (false,false,1) and SmallVec::<A>::into_inner [A/#0] (false,true,3). Num-traits has no observed old-bit collision. These are witnesses against the single-bit-only decoder, not a decoder receiving other context. No claim that all same printed paths are cross-version identities, or that all 52 visits are distinct owners. No reverse true-to-false observed; no universal implication follows. No changed actual historical verification outcomes inferred from transplanted local predicates.

Artifacts: native 17137141841 (36406 bytes, SHA-256 472fad75c4081e14f906d1d6f9a20fac795f7c01b0f0c19ef882e877bf60998b); December 17137941317 (36210 bytes, SHA-256 1ffc245cea86576500e9a885ab1289c16e33bb2fe5567d5d4caeb257f6873958). Digests advertised in original job logs and artifact metadata; archive refresh requested. Each artifact includes per-visit TSV, summaries, extracted original and historical predicate and compiler metadata. Both jobs succeeded; C1 empirical local diagnostic satisfied, novelty gate remains open. Next compare other reasonable observation families, constrain consumer side inputs and adaptation model, and hold out real future client changes. No further Lean lemma restating standard determinacy needed.

Follow-up [PROJECTION_FRONTIER.md](PROJECTION_FRONTIER.md): nine predeclared observation families on both pins, finite collision counts and retrospective joint/holdout replay passed. Substituted flags zero errors on real libraries, fail joint task with designed controls. No universal sufficiency, cost or novelty claim.
