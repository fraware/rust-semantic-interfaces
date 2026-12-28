//! E3 private experiment: observe clause evaluation, not complete instantiation validity.
#![feature(rustc_private)]
extern crate rustc_driver;
extern crate rustc_interface;
extern crate rustc_middle;
extern crate rustc_infer;
extern crate rustc_trait_selection;
extern crate rustc_public;

use rustc_infer::infer::TyCtxtInferExt;
use rustc_middle::ty::{self, TyCtxt, TypingMode};
use rustc_public::{CrateDef, rustc_internal};
use rustc_public::mir::Mutability;
use rustc_public::ty::{FnDef, GenericArgKind, GenericArgs, Region, RegionKind, RigidTy, Ty, TyConst, UintTy};
use rustc_trait_selection::traits::{Obligation, ObligationCause, ObligationCtxt};
use std::ops::ControlFlow;

fn evaluate(tcx: TyCtxt<'_>, function: FnDef, args: &GenericArgs, own_only: bool) -> (bool, usize) {
    let def = rustc_internal::internal(tcx, function.def_id());
    let substitution = rustc_internal::internal(tcx, args);
    let clauses = tcx.clauses_of(def);
    let inference = tcx.infer_ctxt().build(TypingMode::PostAnalysis);
    let obligations = ObligationCtxt::new(&inference);
    let mut count = 0;
    if own_only {
        for (clause, _) in clauses.instantiate_own(tcx, substitution) {
            obligations.register_obligation(Obligation::new(tcx, ObligationCause::dummy(),
                ty::ParamEnv::empty(), clause.skip_normalization()));
            count += 1;
        }
    } else {
        for (clause, _) in clauses.instantiate(tcx, substitution) {
            obligations.register_obligation(Obligation::new(tcx, ObligationCause::dummy(),
                ty::ParamEnv::empty(), clause.skip_normalization()));
            count += 1;
        }
    }
    (obligations.evaluate_obligations_error_on_ambiguity().no_errors(), count)
}

fn analyze(tcx: TyCtxt<'_>) -> ControlFlow<()> {
    let krate = rustc_public::local_crate();
    let adts = krate.adts();
    let get_ty = |name: &str| adts.iter().find(|adt| adt.trimmed_name() == name).expect("local ADT").ty();
    let good = get_ty("Good");
    let bad = get_ty("Bad");
    let u32_ty = Ty::from_rigid_kind(RigidTy::Uint(UintTy::U32));
    let static_ref = Ty::new_ref(Region { kind: RegionKind::ReStatic }, u32_ty, Mutability::Not);
    let ty_arg = GenericArgKind::Type;
    let const_arg = |n| GenericArgKind::Const(TyConst::try_from_target_usize(n).expect("usize"));
    let functions = krate.fn_defs();
    let cases = [
        ("parent-positive", "inherited", vec![ty_arg(good)]),
        ("parent-negative", "inherited", vec![ty_arg(bad)]),
        ("const-bound-positive", "const_bound", vec![ty_arg(good), const_arg(3)]),
        ("const-bound-negative", "const_bound", vec![ty_arg(good), const_arg(4)]),
        ("guard-positive", "guard", vec![const_arg(4)]),
        ("guard-negative", "guard", vec![const_arg(2)]),
        ("static-owned", "static_bound", vec![ty_arg(good)]),
        ("static-reference", "static_bound", vec![ty_arg(static_ref)]),
    ];
    for (id, name, arguments) in cases {
        let function = *functions.iter().find(|f| {
            tcx.item_name(rustc_internal::internal(tcx, f.def_id())).as_str() == name
        }).expect("function");
        let args = GenericArgs(arguments);
        let (own_ok, own_n) = evaluate(tcx, function, &args, true);
        let (all_ok, all_n) = evaluate(tcx, function, &args, false);
        let def = rustc_internal::internal(tcx, function.def_id());
        let required_n = tcx.instance_mir(ty::InstanceKind::Item(def)).required_consts().len();
        println!("E3\t{id}\t{own_ok}\t{all_ok}\t{own_n}\t{all_n}\t{required_n}");
    }
    ControlFlow::Continue(())
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    assert_eq!(args.len(), 3, "usage: driver FIXTURE SYSROOT");
    let compiler_args = vec![
        "rustc".into(), "--crate-type=lib".into(), "--crate-name=e3_fixture".into(),
        "--edition=2021".into(), "--emit=metadata".into(), "--sysroot".into(),
        args[2].clone(), args[1].clone(),
    ];
    rustc_public::run_with_tcx!(&compiler_args, analyze).expect("compiler callback");
}
