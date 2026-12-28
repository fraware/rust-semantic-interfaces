//! Private read-only experiment on pinned rustc APIs; not a proposed public API.
//! Predicate evaluation follows the approach in Kani PR #4706,
//! kani-compiler/src/kani_middle/codegen_units.rs (args_satisfy_predicates).
#![feature(rustc_private)]
extern crate rustc_driver;
extern crate rustc_interface;
extern crate rustc_middle;
extern crate rustc_infer;
extern crate rustc_trait_selection;
extern crate rustc_public;

use rustc_infer::infer::TyCtxtInferExt;
use rustc_middle::ty::{self, TyCtxt, TypingMode};
use rustc_public::{CrateDef, CrateDefType, rustc_internal};
use rustc_public::ty::{FnDef, GenericArgKind, GenericArgs, RigidTy, TraitRef, Ty, UintTy};
use rustc_trait_selection::traits::{Obligation, ObligationCause, ObligationCtxt};
use std::ops::ControlFlow;

// This reports whether this particular obligation evaluation returned no errors.
// It is NOT a proof of all semantic obligations or a general well-formedness check.
fn evaluate(tcx: TyCtxt<'_>, function: FnDef, args: &GenericArgs, traits_only: bool) -> bool {
    let def = rustc_internal::internal(tcx, function.def_id());
    let substitution = rustc_internal::internal(tcx, args);
    let predicates = tcx.clauses_of(def).instantiate(tcx, substitution);
    let inference = tcx.infer_ctxt().build(TypingMode::PostAnalysis);
    let obligations = ObligationCtxt::new(&inference);
    for (predicate, _) in predicates {
        let predicate = predicate.skip_normalization();
        if !traits_only || predicate.as_trait_clause().is_some() {
            obligations.register_obligation(Obligation::new(
                tcx, ObligationCause::dummy(), ty::ParamEnv::empty(), predicate,
            ));
        }
    }
    obligations.evaluate_obligations_error_on_ambiguity().no_errors()
}

fn analyze(tcx: TyCtxt<'_>) -> ControlFlow<()> {
    let krate = rustc_public::local_crate();
    let adts = krate.adts();
    let local_ty = |name: &str| {
        adts.iter().find(|adt| adt.trimmed_name() == name).expect("local ADT").ty()
    };
    let good = local_ty("Good");
    let bad = local_ty("Bad");
    let left = local_ty("Left");
    let u32_ty = Ty::from_rigid_kind(RigidTy::Uint(UintTy::U32));
    let u64_ty = Ty::from_rigid_kind(RigidTy::Uint(UintTy::U64));
    let functions = krate.fn_defs();
    let cases = [
        ("copy-positive", "copy_bound", vec![good]),
        ("copy-negative", "copy_bound", vec![bad]),
        ("relation-positive", "relation_bound", vec![left, u32_ty]),
        ("relation-negative", "relation_bound", vec![left, u64_ty]),
        ("assoc-positive", "assoc_bound", vec![left, u32_ty]),
        ("assoc-negative", "assoc_bound", vec![left, u64_ty]),
    ];
    for (id, function, types) in cases {
        let function = *functions.iter().find(|f| f.trimmed_name() == function).expect("function");
        let args = GenericArgs(types.into_iter().map(GenericArgKind::Type).collect());
        println!("E2\t{id}\t{}\t{}", evaluate(tcx, function, &args, true), evaluate(tcx, function, &args, false));
    }
    let relation = *krate.trait_decls().iter().find(|t| t.trimmed_name() == "Relation").expect("Relation");
    let a = TraitRef::new(relation, left, &GenericArgs(vec![GenericArgKind::Type(u32_ty)]));
    let b = TraitRef::new(relation, left, &GenericArgs(vec![GenericArgKind::Type(u64_ty)]));
    assert_eq!(a.self_ty(), b.self_ty());
    assert_eq!(a.def_id, b.def_id);
    assert_ne!(a.args(), b.args());
    println!("PUBLIC\tgeneric-argument-distinguished\ttrue");
    // Observe only constructor behavior; never submit malformed references to the solver.
    let missing_rhs = TraitRef::try_new(relation, GenericArgs(vec![GenericArgKind::Type(left)]));
    println!("PUBLIC\tmissing-argument-constructor-accepted\t{}", missing_rhs.is_ok());
    assert!(TraitRef::try_new(relation, GenericArgs(vec![])).is_err());
    println!("PUBLIC\tempty-argument-constructor-rejected\ttrue");
    ControlFlow::Continue(())
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    assert_eq!(args.len(), 3, "usage: driver FIXTURE SYSROOT");
    let compiler_args = vec![
        "rustc".into(), "--crate-type=lib".into(), "--crate-name=e2_fixture".into(),
        "--edition=2021".into(), "--emit=metadata".into(), "--sysroot".into(),
        args[2].clone(), args[1].clone(),
    ];
    rustc_public::run_with_tcx!(&compiler_args, analyze).expect("compiler callback");
}
