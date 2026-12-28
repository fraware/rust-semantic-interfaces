# Interface specification and decision history

## Candidate

The 23-line patch in [review/candidate.patch](../review/candidate.patch) adds `DefId::required_consts(&self) -> Option<Vec<crate::mir::ConstOperand>>` and an internal method forwarding the selected MIR required-constant list through the existing stable conversion. Both pinned source files have identical blobs. No existing public executable-body policy changes.

**Contract, experimental:** for a session-valid definition, if internal MIR availability is false or the definition is a trivial constant, return None without querying its body. Otherwise query the selected internal body and its optional retained list. If the list is absent, None. If present, Some of the complete converted operand sequence, preserving order and multiplicity. Some(empty) means available empty metadata, not success of compilation. Selected body metadata (including certain intrinsic placeholder bodies) does not assert runtime semantics, evaluate constants, compute transitive closure or certify eligibility. Public handles are session-scoped, not persistent cross-version identities. Uncomputed-list behavior has not been directly exercised.

The internal bridge uses instance_mir(InstanceKind::Item(did)); the proposed guard directly accesses cx.tcx, which is provisional and may warrant bridge encapsulation. No generic guarantee that the selected body is suitable for every definition. Do not change None into empty. No claim of compiler or solver soundness.

## Why this scope?

Trait query candidate Q=(self type, trait identity, arguments, parameter environment, reasoning mode) motivated E1–E3. Full instantiated clauses evaluated under defined assumptions are not proof of global well-formedness or codegen success. Ground solver no_errors is not a completeness theorem; ambiguity/failure is not proof of falsehood. E4–E6 exposed a separate concrete required-constant boundary, where retained unevaluated keys are missing from traversed public MIR even when codegen still checks them. The 23-line accessor is the smallest implemented contribution for that specific downstream extraction, not a solution to all semantic queries.

## Availability and decision policy

Kani raw is_mir_available differs from public has_body, which excludes must-override intrinsics and trivial constants. Initial conservative None -> true skip produced extra skips. Hybrid fallback preserves behavior at cost of retaining dependency. Broad guard was narrowed after finding CTFE/promoted assertions on trivial constants. Current candidate lifts only the intrinsic exclusion for metadata; no placeholder executable MIR exposed. Still investigate uncomputed lists, remaining owners, arbitrary sessions and version evolution. True is conservative skip, not a proof of unsafe execution.

## Eager vs lazy

Eager projects n operands; lazy demands k<=n, with possible per-item query overhead. E6e demonstrated early-match benefit and full-scan costs. E6f real sample max n=12, demanded 96.5%. Eager selected for minimal API and simpler session semantics; no empirical superiority claim. Reopen choice only if paired representative workloads or maintainer needs justify it.

## Trust boundary

Internal compiler data and conversion are shared by both reference and projection. Differential equality supports forwarding fidelity, not independent correctness. Kani still uses internal traversal, substitution, classification, flags and availability. The migration removes one direct required-constant extraction. A2 stock, patched-original and patched-migrated arms matched the pinned selected workload on original artifact replay and a fresh execution; general correctness remains open. Lean abstract theorems conditional on models; no verified Rust implementation or external ABI/stability promise.

See [A3 source audit](A3_BOUNDARIES.md) for pinned provider paths, constructor initialization, session validity and uncomputed-list reachability limits; direct tests and const-error control are in private PR #21. Contract is scoped to session-valid after-analysis item handles, not all internal InstanceKinds or arbitrary compiler phases.

A3 observed native placeholder Some(empty) in eight sampled intrinsics, and December coverage failure before intrinsic rows. Exact upstream 7d1f0a94 changes availability policy (removal of fake intrinsic MIR). The candidate's conditional availability contract predicts None for unavailable handles; corrected rerun tests this explicitly. Do not prescribe equality of metadata values across versions when provider semantics legitimately changes.

A3 corrected run passed all selected direct and downstream diagnostic checks. On native, 178/211 enumerated must-override intrinsics carried empty lists; December 0/216 have MIR. Every public executable-body policy check matched; no uncomputed list observed in 982 item rows. Conditional availability semantics verified for these selected cases, not arbitrary future versions. A4 source audit: one direct internal extraction read removed; remaining raw MIR traversal and semantic dependencies explicit in EVOLUTION_EVIDENCE.md.
