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
worklist!(lazy, "/lazy.rs");
fn classify_lazy<'tcx>(tcx: TyCtxt<'tcx>, owner: DefId, args: ty::GenericArgs<'tcx>) -> Option<bool> {
    let mut operands = owner.required_consts_iter()?;
    Some(operands.any(|op| {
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




use std::hint::black_box;
use std::time::Instant;


fn time(f: impl Fn() -> bool, iters: usize) -> u128 {
    let start = Instant::now();
    for _ in 0..iters { black_box(f()); }
    start.elapsed().as_nanos()
}

fn analyze(tcx: TyCtxt<'_>) -> ControlFlow<()> {
    let krate=rustc_public::local_crate();
    let deps=rustc_public::external_crates();
    let dep=deps.iter().find(|c| c.name=="e6c_dependency").expect("external crate");
    // Public iterator must reproduce the full list, preserve empty versus unavailable,
    // and allow public queries while an iterator is live.
    for f in krate.fn_defs().into_iter().chain(dep.fn_defs()) {
        let id=f.def_id();
        let eager=id.required_consts();
        let lazy=id.required_consts_iter().map(|mut it| {
            let n=it.len();
            assert_eq!(it.size_hint(),(n,Some(n)));
            let mut out=Vec::new();
            while let Some(op)=it.next() {
                black_box(id.name());
                black_box(op.const_.kind());
                // A nested iterator can be created and advanced while this one lives.
                let nested=id.required_consts_iter().expect("available").next();
                assert_eq!(nested,eager.as_ref().unwrap().first().cloned());
                out.push(op);
                assert_eq!(it.len(),n-out.len());
            }
            assert!(it.next().is_none());
            out
        });
        assert_eq!(eager,lazy,"iterator equality {}",id.name());
        println!("ITER\t{}\t{}",id.name(),eager.as_ref().map_or(-1,|v|v.len() as isize));
    }
    let adt=dep.adts().into_iter().find(|a|a.trimmed_name().ends_with("NonBody")).expect("external ADT");
    assert!(adt.def_id().required_consts_iter().is_none());
    println!("UNAVAILABLE\tADT");
    for f in krate.fn_defs().into_iter().filter(|f|f.trimmed_name().starts_with("bench_") || f.trimmed_name().starts_with("cross_")) {
        let name=f.trimmed_name();
        let def=rustc_internal::internal(tcx,f.def_id());
        let body=tcx.instance_mir(ty::InstanceKind::Item(def));
        let args=ty::GenericArgs::identity_for_item(tcx,def);
        let is_bench=name.starts_with("bench_");
        if is_bench {
            // Reference includes body lookup, unlike E6c. All paths get same owner and args.
            let a=|| {let def=black_box(def);
                assert!(tcx.is_mir_available(def));
                original::local(tcx,tcx.instance_mir(ty::InstanceKind::Item(def)),black_box(args))};
            let b=||classify_public(tcx,black_box(f.def_id()),black_box(args)).expect("available");
            let c=||classify_lazy(tcx,black_box(f.def_id()),black_box(args)).expect("available");
            let expected=!name.ends_with("_none");
            assert_eq!((a(),b(),c()),(expected,expected,expected));
            // Measure actual number of operands demanded by the lazy classifier's predicate.
            let mut seen=0usize;
            let matched=f.def_id().required_consts_iter().unwrap().any(|op|{
                seen+=1;
                let ConstantKind::Unevaluated(uneval)=op.const_.kind() else{return false;};
                let def=rustc_internal::internal(tcx,uneval.def.def_id());
                let raw=rustc_internal::internal(tcx,&uneval.args);
                let substituted=ty::EarlyBinder::bind(tcx,raw).instantiate(tcx,args).skip_normalization();
                let inline=tcx.def_kind(def)==rustc_hir::def::DefKind::AnonConst
                    && tcx.anon_const_kind(def)==ty::AnonConstKind::NonTypeSystemInline;
                substituted.has_type_flags(if inline {ty::TypeFlags::HAS_TY_PARAM|ty::TypeFlags::HAS_CT_PARAM}
                    else {ty::TypeFlags::HAS_CT_PARAM})
            });
            assert_eq!(matched,expected);
            for _ in 0..100 {black_box(a());black_box(b());black_box(c());}
            for round in 0..9 {
                let mut times=[0u128;3];
                for offset in 0..3 {
                    let i=(round+offset)%3;
                    times[i]=match i {0=>time(a,500),1=>time(b,500),_=>time(c,500)};
                }
                println!("LOCAL\t{name}\t{}\t{seen}\t{expected}\t{round}\t500\t{}\t{}\t{}",body.required_consts().len(),times[0],times[1],times[2]);
            }
        }
        let a=||original::root(tcx,black_box(f));
        let b=||migrated::root(tcx,black_box(f));
        let c=||lazy::root(tcx,black_box(f));
        let expected=if is_bench {!name.ends_with("_none")} else {true};
        assert_eq!((a(),b(),c()),(expected,expected,expected),"{name}");
        for _ in 0..50 {black_box(a());black_box(b());black_box(c());}
        for round in 0..9 {
            let mut times=[0u128;3];
            for offset in 0..3 {
                let i=(round+offset)%3;
                times[i]=match i {0=>time(a,200),1=>time(b,200),_=>time(c,200)};
            }
            println!("ROOT\t{name}\t{expected}\t{round}\t200\t{}\t{}\t{}",times[0],times[1],times[2]);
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
