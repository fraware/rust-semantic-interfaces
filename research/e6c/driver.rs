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


use std::hint::black_box;
use std::time::Instant;

fn analyze(tcx: TyCtxt<'_>) -> ControlFlow<()> {
    let krate=rustc_public::local_crate();
    let deps=rustc_public::external_crates();
    let dep=deps.iter().find(|c| c.name=="e6c_dependency").expect("external crate");
    let external=dep.fn_defs();
    for (name, expected) in [("clean",Some(false)),("direct",Some(true)),("hidden",Some(true)),
        ("wrapper",Some(true)),("closure_guard",Some(true)),("async_guard",Some(true)),("ordinary",None)] {
        let f=*external.iter().find(|f| f.trimmed_name()==name || f.name().ends_with(&format!("::{name}"))).expect("external function");
        let def=rustc_internal::internal(tcx,f.def_id());
        let public=f.def_id().required_consts();
        let available=tcx.is_mir_available(def);
        if available {
            let body=tcx.instance_mir(ty::InstanceKind::Item(def));
            let reference: Option<Vec<rustc_public::mir::ConstOperand>> = body.required_consts.as_ref()
                .map(|list|list.iter().map(|op|rustc_internal::stable(op.clone())).collect());
            assert_eq!(public,reference,"external {name}");
        } else {
            assert!(public.is_none());
        }
        if let Some(expect)=expected {
            assert!(available && public.is_some(),"generic MIR {name}");
            let a=original::root(tcx,f);
            let b=migrated::root(tcx,f);
            assert_eq!(a,b,"external root {name}");
            assert_eq!(a,expect,"external root expectation {name}");
            println!("EXTERNAL\t{name}\t{available}\t{}\t{a}\t{b}",public.as_ref().unwrap().len());
        } else {
            println!("AVAIL\t{name}\t{available}\t{}",public.is_some());
        }
    }
    let absent=external.iter().find(|f| f.trimmed_name().ends_with("absent")).expect("absent");
    assert!(absent.def_id().required_consts().is_none());
    let adt=dep.adts().into_iter().find(|a|a.trimmed_name().ends_with("NonBody")).expect("external ADT");
    assert!(adt.def_id().required_consts().is_none());
    println!("UNAVAILABLE\tmethod\tADT");
    for name in ["cross_root","cross_closure","cross_async"] {
        let f=*krate.fn_defs().iter().find(|f| f.trimmed_name()==name).expect("local root");
        let a=original::root(tcx,f);
        let b=migrated::root(tcx,f);
        println!("CROSS\t{name}\t{a}\t{b}");
        assert!(a && b);
    }
    // Warm, repeated local classifier microbenchmark. No compiler queries are timed cold.
    // Both implementations use the same body and identity arguments. Time the actual
    // classification path, not merely traversal; public conversion is included.
    for f in krate.fn_defs().into_iter().filter(|f|f.trimmed_name().starts_with("bench_")) {
        let name=f.trimmed_name();
        let def=rustc_internal::internal(tcx,f.def_id());
        let body=tcx.instance_mir(ty::InstanceKind::Item(def));
        let args=ty::GenericArgs::identity_for_item(tcx,def);
        let a=||original::local(tcx,black_box(body),black_box(args));
        let b=||classify_public(tcx,black_box(f.def_id()),black_box(args)).expect("list");
        let result=a();
        assert_eq!(result,b());
        assert_eq!(result,!name.ends_with("_none"));
        let count=body.required_consts().len();
        let projected=f.def_id().required_consts().unwrap();
        assert_eq!(count,projected.len());
        for _ in 0..100 {black_box(a());black_box(b());}
        let iters=500u128;
        for round in 0..7 {
            let time_a=|| {let start=Instant::now();for _ in 0..iters {black_box(a());}start.elapsed().as_nanos()};
            let time_b=|| {let start=Instant::now();for _ in 0..iters {black_box(b());}start.elapsed().as_nanos()};
            let (old,new)=if round%2==0 {(time_a(),time_b())} else {let new=time_b();(time_a(),new)};
            println!("BENCH\t{name}\t{count}\t{result}\t{round}\t{iters}\t{old}\t{new}");
        }
    }
    ControlFlow::Continue(())
}
fn main() {
    let args:Vec<String>=std::env::args().collect();
    assert_eq!(args.len(),5,"fixture sysroot external-rlib mir-opt");
    let compiler_args=vec!["rustc".into(),"--crate-type=lib".into(),"--crate-name=e6c_fixture".into(),
        "--edition=2021".into(),"--emit=metadata".into(),"--sysroot".into(),args[2].clone(),
        "--extern".into(),format!("e6c_dependency={}",args[3]),format!("-Zmir-opt-level={}",args[4]),args[1].clone()];
    rustc_public::run_with_tcx!(&compiler_args,analyze).expect("callback");
}
