# A3 semantic boundary source audit (17 December 2026)

Private research, unchanged 23-line candidate. Source inspected at both Rust revisions listed below; experimental outcomes not yet available at initial checkpoint. [A3 draft PR #21](https://github.com/fraware/rust-semantic-interfaces/pull/21), revision 340220a2cfd07569eba36f4d2902c2d0527c400c, [CI 50059899333](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50059899333).

## Pinned source provenance

Native N = 137d1d49458b73b7b85d2c1599d8730886d65e47; December D = a27f10be2667d9e20097e243fd5e9c25c6b5c7fe. Blob IDs independently retrieved from GitHub at each pin. Line numbers locate selected symbols (not full proof of provider behavior).

| Rust source path | N blob / line | D blob / line | Observed mechanism |
|---|---|---|---|
| compiler/rustc_middle/src/mir/mod.rs | 786563805832f18a7e58b7bcfc09df0b9976ab72:725 | 90ad13481a5e32bc81d1526991007b04e430d668:718 | Body has optional required_consts; strict method panics if unset. |
| compiler/rustc_middle/src/ty/mod.rs | 53e4cf0f92e89da92cac2b1638ce76db80adaff2:1996 | eddfd95da04383fc4d3debc7e9fff7e7c8c61d70:2041 | instance_mir dispatcher. |
| compiler/rustc_mir_transform/src/lib.rs | e8788854a8d82692789950c6640eeeac699f3b96:477 | 35ee920d9b8505c79b635ac0b8fc8c4ec9e84ece:507 | collect required consts before promotion. |
| compiler/rustc_mir_transform/src/shim.rs | 3296d1ca87f33b583f84d211cefd963abf552d87:404 | eb30b7177cba7b34f62cadb343429a3c2e419217:414 | generated body initializes empty list. |
| compiler/rustc_mir_transform/src/required_consts.rs | b418ede42f06f8469d8f2dea41d4e78b8d9df9ed:14 | same:14 | visitor populates list. |
| compiler/rustc_public_bridge/src/context/impls.rs | 1290273f2c408e4ef298b166499a6d7d603c9572:142 | d9df89dbf6a6b1402c17de9aacb71aad2f02236b:142 | bridge selects Item instance MIR. |
| compiler/rustc_public/src/compiler_interface.rs | d8021447be79d0955876120bcc5481829eac68b4:932 | same:932 | scoped context assertion. |
| compiler/rustc_public/src/rustc_internal/mod.rs | d127a62862e78742bcc594111a24ed080df23528:77 | same:77 | fresh session tables. |

## Boundary model and evidence obligations

- **No MIR:** return None before body query. Test trait declarations and external ADT, including distinct no-MIR reason in raw trace.
- **Trivial constants:** mir_for_ctfe and promotion paths explicitly exclude these. Return None even if is_mir_available is true. Do not query their body to confirm the guard.
- **Generated constructors:** at the native pin mir_keys inserts tuple struct/variant constructors, instance_mir selects CTFE, inner_mir_for_ctfe dispatches to build_adt_ctor, which uses new_body; new_body explicitly sets Some(empty) before optimization. Test generated constructors at both pins. This is not a general statement about all shims/InstanceKinds.
- **Ordinary functions and CTFE:** required_consts is collected before promotion. Native instance_mir routes const, static, assoc const, constructors and anon consts to CTFE, comptime-only functions to CTFE, ordinary/ordinary const functions to optimized MIR. Test actual bounded local mir_keys, including static, const, closures, async, generic methods, hidden and repeated const blocks. Any query panic is a failure, not a row to drop.
- **Uncomputed lists:** Body::new initializes None; required_consts() panics on unset list. The candidate uses the optional field. The regular MIR path and constructor path initialize lists. This source trace is evidence for those paths, not a complete reachability proof for every valid owner, metadata decoder, synthetic body or compiler-error state. The after-analysis test records whether a nontrivial available selected body has None. Zero observations does not prove unreachability. Do not force earlier query stages, mutate rustc internals or fabricate an invalid session to claim public reachability. If genuinely observed, compare with original Kani strict extraction and isolate affected path; None->true in migration could change behavior and must be investigated.
- **Intrinsic placeholders:** do not change public has_body; probe up to eight core functions for which raw availability holds, the trivial guard does not apply and intrinsic must_be_overridden is true. Differential check list only; no assertion about execution. Require nonzero cases rather than silently omit.
- **Cross-crate:** separate dependency with generic guarded/clean functions, bodyless trait method and ADT. Exported MIR metadata is not universal; match reference for selected handles.
- **Session validity:** rustc_internal::run builds fresh tables; public access asserts a thread-local context; nested context is rejected. Handles are session-scoped, not persistent, and there is no stale-handle guarantee. An invalid handle in a different active session may be misinterpreted; never use one as an admissible input. No attempt to validate all misuse or assert memory safety beyond existing compiler implementation.

## Downstream negative control

Kani pin 5cc279ed661517b473331148347c7c8c72523c9e: tests/script-based-pre/cargo_autoharness_const_eval_error. Exact fixture tree b11c98a47048209fbb6b8b862b8a3b3fd41c2379; run.sh b02573db07eaff868aa55b8435077827b003ee9b; expected adcec94397cdae1b3adfa4e9b09c80e2d1289. Existing script preserves exit code except that panic/ICE returns 2. Require three arms to match exact upstream expected diagnostic lines, E0080, exit 1 and no panic/ICE. Reuse A2 clean builds and lock/fixture provenance; no edited expectations. This tests error-path behavior, not all erroneous source programs.

## Gate and stopping rule

A3 initial jobs: two exact pinned compiler builds with opt 0/3 direct boundary probes, one three-arm native Kani const-error control. All must pass, any unexplained semantic/coverage discrepancy blocks A3; distinguish reporting/build errors from semantic counterexamples. A1 native compiletest remains independently gated. Archive all results, including failures, and document uncomputed-list reachability limitations. No new API or upstream patch is justified by the audit alone.
