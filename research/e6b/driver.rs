//! Differential test: actual Kani worklist, one extraction call changed.
#![feature(rustc_private)]
#![allow(dead_code)]
extern crate rustc_driver;
extern crate rustc_interface;
extern crate rustc_middle;
extern crate rustc_hir;
extern crate rustc_data_structures;
extern crate rustc_public;

use rustc_middle::ty::{self, TyCtxt, TypeVisitableExt};
use rustc_public::{CrateDef, rustc_internal, DefId};
use rustc_public::ty::ConstantKind;
use std::ops::ControlFlow;

fn classify_public<'tcx>(tcx: TyCtxt<'tcx>, owner: DefId, args: ty::GenericArgs<'tcx>) -> Option<bool> {
    let operands = owner.required_consts()?;
    Some(operands.iter().any(|op| {
        let ConstantKind::Unevaluated(uneval) = op.const_.kind() else { return false; };
        let def = rustc_internal::internal(tcx, uneval.def.def_id());
        let raw = rustc_internal::internal(tcx, &uneval.args);
        let substituted = ty::EarlyBinder::bind(tcx, raw).instantiate(tcx, args).skip_normalization();
        let inline = tcx.def_kind(def) == rustc_hir::def::DefKind::AnonConst
            && tcx.anon_const_kind(def) == ty::AnonConstKind::NonTypeSystemInline;
        let flags = if inline { ty::TypeFlags::HAS_TY_PARAM | ty::TypeFlags::HAS_CT_PARAM }
                    else { ty::TypeFlags::HAS_CT_PARAM };
        substituted.has_type_flags(flags)
    }))
}

macro_rules! worklist {
    ($module:ident, $file:literal) => {
        mod $module {
            use rustc_middle::ty::{self, TyCtxt};
            use rustc_public::{CrateDef, rustc_internal};
            use rustc_public::ty::FnDef;
            use rustc_data_structures::fx::FxHashSet;
            use rustc_hir::def_id::DefId;
            include!(concat!(env!("E6B_EXTRACT"), $file));
            pub(super) fn root(tcx: TyCtxt<'_>, f: FnDef) -> bool {
                has_generic_const_precondition(tcx, f)
            }
            pub(super) fn local<'tcx>(tcx: TyCtxt<'tcx>, body: &rustc_middle::mir::Body<'tcx>,
                args: ty::GenericArgs<'tcx>) -> bool {
                body_has_generic_const_block(tcx, body, args)
            }
        }
    };
}
worklist!(original, "/original.rs");
worklist!(migrated, "/migrated.rs");

fn analyze(tcx: TyCtxt<'_>) -> ControlFlow<()> {
    let krate = rustc_public::local_crate();
    let fns = krate.fn_defs();
    let cases = [
        ("clean", false), ("direct", true), ("hidden", true),
        ("wrapper", true), ("type_guard", true), ("nested", true),
        ("closure_guard", true), ("closure_clean", false),
        ("async_guard", true), ("async_clean", false),
    ];
    for (name, expected) in cases {
        let f = *fns.iter().find(|f| f.trimmed_name()==name).expect("root");
        let a = original::root(tcx, f);
        let b = migrated::root(tcx, f);
        println!("ROOT\t{name}\t{a}\t{b}\t{expected}");
        assert_eq!(a,b,"worklist {name}");
        assert_eq!(a,expected,"root expectation {name}");
    }
    let mut closure_count=0;
    let mut coroutine_count=0;
    let mut guarded_closures=0;
    let mut guarded_coroutines=0;
    for local in tcx.mir_keys(()).iter() {
        let def = local.to_def_id();
        if tcx.def_kind(def) != rustc_hir::def::DefKind::Closure { continue; }
        let kind = if tcx.coroutine_kind(def).is_some() { "coroutine" } else { "closure" };
        let body = tcx.instance_mir(ty::InstanceKind::Item(def));
        let public: DefId = rustc_internal::stable(def);
        let reference: Option<Vec<rustc_public::mir::ConstOperand>> = body.required_consts.as_ref()
            .map(|list| list.iter().map(|op| rustc_internal::stable(op.clone())).collect());
        let result = public.required_consts();
        assert_eq!(reference,result,"projection {}",tcx.def_path_str(def));
        let args=ty::GenericArgs::identity_for_item(tcx,def);
        let a=original::local(tcx,body,args);
        let b=classify_public(tcx,public,args);
        println!("OWNER\t{kind}\t{}\t{a}\t{b:?}\t{}",tcx.def_path_str(def),result.as_ref().map_or(0,Vec::len));
        assert_eq!(Some(a),b);
        if kind=="closure" { closure_count+=1; guarded_closures+=usize::from(a); }
        else { coroutine_count+=1; guarded_coroutines+=usize::from(a); }
    }
    assert!(closure_count>=2 && coroutine_count>=2);
    assert!(guarded_closures>=1 && guarded_coroutines>=1);
    println!("COUNTS\t{closure_count}\t{coroutine_count}\t{guarded_closures}\t{guarded_coroutines}");
    let absent = fns.iter().find(|f| f.trimmed_name().ends_with("absent")).expect("absent");
    assert!(absent.def_id().required_consts().is_none());
    let adt=krate.adts().into_iter().find(|a| a.trimmed_name()=="NonBody").expect("ADT");
    assert!(adt.def_id().required_consts().is_none());
    println!("UNAVAILABLE\tbodyless-method\tADT");
    ControlFlow::Continue(())
}
fn main() {
    let args: Vec<String>=std::env::args().collect();
    assert_eq!(args.len(),4);
    let compiler_args=vec!["rustc".into(),"--crate-type=lib".into(),"--crate-name=e6b_fixture".into(),
        "--edition=2021".into(),"--emit=metadata".into(),"--sysroot".into(),
        args[2].clone(),format!("-Zmir-opt-level={}",args[3]),args[1].clone()];
    rustc_public::run_with_tcx!(&compiler_args,analyze).expect("compiler callback");
}
