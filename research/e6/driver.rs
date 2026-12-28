//! Differential execution against the verbatim Kani helper.
#![feature(rustc_private)]
extern crate rustc_driver;
extern crate rustc_interface;
extern crate rustc_middle;
extern crate rustc_hir;
extern crate rustc_public;
use rustc_middle::ty::{self, TyCtxt};
use rustc_public::{CrateDef, rustc_internal};
use rustc_public::ty::{GenericArgKind, GenericArgs, RigidTy, Ty, TyConst, UintTy};
use std::ops::ControlFlow;
mod migrated;
mod original {
    use rustc_middle::ty::{self, TyCtxt};
    include!(env!("E6_KANI_EXTRACT"));
    pub(super) fn classify<'tcx>(tcx: TyCtxt<'tcx>, body: &rustc_middle::mir::Body<'tcx>,
        args: ty::GenericArgs<'tcx>) -> bool {
        body_has_generic_const_block(tcx, body, args)
    }
}
fn analyze(tcx: TyCtxt<'_>) -> ControlFlow<()> {
    let krate = rustc_public::local_crate();
    let fns = krate.fn_defs();
    let good = krate.adts().iter().find(|a| a.trimmed_name()=="Good").expect("Good").ty();
    let u32_ty = Ty::from_rigid_kind(RigidTy::Uint(UintTy::U32));
    let t = GenericArgKind::Type;
    let c = |n| GenericArgKind::Const(TyConst::try_from_target_usize(n).expect("usize"));
    let cases = [
        ("clean", vec![c(2)], Some(false)),
        ("direct", vec![c(2)], Some(true)),
        ("hidden", vec![c(2)], Some(true)),
        ("type_guard", vec![t(u32_ty)], Some(true)),
        ("mixed", vec![t(u32_ty), c(2)], Some(true)),
        ("associated", vec![t(good)], Some(false)),
        ("wrapper", vec![c(2)], None),
        ("nested", vec![t(u32_ty), c(2)], None),
        ("nongeneric", vec![], Some(false)),
    ];
    for (name, concrete, expected_identity) in cases {
        let f = *fns.iter().find(|f| f.trimmed_name()==name).expect("function");
        let def = rustc_internal::internal(tcx, f.def_id());
        let body = tcx.instance_mir(ty::InstanceKind::Item(def));
        let concrete = rustc_internal::internal(tcx, &GenericArgs(concrete));
        let identity = ty::GenericArgs::identity_for_item(tcx, def);
        for (mode, args) in [("identity", identity), ("concrete", concrete)] {
            let reference = original::classify(tcx, body, args);
            let actual = migrated::body_has_generic_const_block_public(tcx, f, args);
            println!("E6\t{name}\t{mode}\t{reference}\t{actual:?}");
            assert_eq!(actual, Some(reference), "{name}/{mode}");
            if mode=="identity" {
                if let Some(expected) = expected_identity { assert_eq!(reference, expected, "{name}"); }
            } else {
                assert!(!reference, "fully concrete arguments: {name}");
            }
        }
    }
    let absent = *fns.iter().find(|f| f.trimmed_name().ends_with("absent")).expect("bodyless method");
    let def = rustc_internal::internal(tcx, absent.def_id());
    let args = ty::GenericArgs::identity_for_item(tcx, def);
    assert_eq!(migrated::body_has_generic_const_block_public(tcx, absent, args), None);
    println!("E6_UNAVAILABLE\tabsent\tNone");
    ControlFlow::Continue(())
}
fn main() {
    let args: Vec<String> = std::env::args().collect();
    assert_eq!(args.len(), 4, "usage: driver FIXTURE SYSROOT MIR_OPT");
    let compiler_args = vec![
        "rustc".into(), "--crate-type=lib".into(), "--crate-name=e6_fixture".into(),
        "--edition=2021".into(), "--emit=metadata".into(), "--sysroot".into(),
        args[2].clone(), format!("-Zmir-opt-level={}", args[3]), args[1].clone(),
    ];
    rustc_public::run_with_tcx!(&compiler_args, analyze).expect("compiler callback");
}
