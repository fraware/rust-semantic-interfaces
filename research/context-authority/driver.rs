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
worklist!(profiled, "/profiled.rs");
mod historical {
    use rustc_middle::ty;
    include!(concat!(env!("E6B_EXTRACT"), "/historical.rs"));
    pub(super) fn local(body: &rustc_middle::mir::Body<'_>) -> bool { body_has_const_param_block(body) }
}

fn old_public<'tcx>(tcx: TyCtxt<'tcx>, owner: DefId) -> Option<bool> {
    Some(owner.required_consts()?.iter().any(|op| {
        let ConstantKind::Unevaluated(u)=op.const_.kind() else { return false; };
        let raw=rustc_internal::internal(tcx,&u.args);
        raw.iter().any(|a| match a.kind() {
            ty::GenericArgKind::Const(c)=>c.has_param(),
            _=>false,
        })
    }))
}
macro_rules! old_worklist {
    ($module:ident,$file:literal)=>{
        mod $module {
            use rustc_middle::ty::{self,TyCtxt};
            use rustc_public::{CrateDef,rustc_internal,ty::FnDef};
            use rustc_data_structures::fx::FxHashSet;
            use rustc_hir::def_id::DefId;
            include!(concat!(env!("E6B_EXTRACT"),$file));
            pub(super) fn root(tcx:TyCtxt<'_>, f:FnDef)->bool {
                has_const_generic_precondition(tcx,f)
            }
        }
    };
}
old_worklist!(old_root,"/old-root.rs");
old_worklist!(old_migrated,"/old-migrated.rs");
old_worklist!(oldwalk_newlocal,"/oldwalk-newlocal.rs");
worklist!(newwalk_oldlocal,"/newwalk-oldlocal.rs");

use std::hint::black_box;



#[derive(Default)]
struct Stats {
    visits: usize, empty: usize, operands: usize, demanded: usize,
    max_list: usize, excluded_intrinsic: usize, excluded_trivial: usize, early: usize,
    current_len: usize, current_demand: usize,
}
thread_local! { static STATS: std::cell::RefCell<Stats> = Default::default(); }


#[derive(Default)]
struct OwnerVisits {
    counts: [usize;2],
    witnesses: [Option<String>;2],
}
thread_local! {
    static OWNER_VISITS: std::cell::RefCell<std::collections::HashMap<rustc_hir::def_id::DefId,OwnerVisits>> =
        Default::default();
}
fn record_owner<'tcx>(def:rustc_hir::def_id::DefId,args:ty::GenericArgs<'tcx>,answer:bool) {
    OWNER_VISITS.with(|all|{
        let mut all=all.borrow_mut();
        let entry=all.entry(def).or_default();
        let idx=usize::from(answer);
        entry.counts[idx]+=1;
        if entry.witnesses[idx].is_none() {
            entry.witnesses[idx]=Some(format!("{args:?}"));
        }
    });
}
fn report_owners(tcx:TyCtxt<'_>) {
    OWNER_VISITS.with(|all|{
        let all=all.borrow();
        let mut entries:Vec<_>=all.iter().collect();
        entries.sort_by_key(|(def,_)|format!("{def:?}"));
        let mut mixed=0;
        for (def,v) in entries {
            if v.counts[0]>0 && v.counts[1]>0 {
                mixed+=1;
                println!("OWNER_COLLISION\t{}\t{:?}\t{}\t{}\t{}\t{}",
                    tcx.def_path_str(*def),def,v.counts[0],v.counts[1],
                    v.witnesses[0].as_ref().unwrap(),v.witnesses[1].as_ref().unwrap());
            }
        }
        let visits:usize=all.values().map(|v|v.counts.iter().sum::<usize>()).sum();
        let errors:usize=all.values().map(|v|v.counts[0].min(v.counts[1])).sum();
        println!("OWNER_SUMMARY\t{}\t{visits}\t{mixed}\t{errors}",all.len());
    });
}
fn direct_control<'tcx>(tcx:TyCtxt<'tcx>, f:rustc_public::ty::FnDef) {
    let def=rustc_internal::internal(tcx,f.def_id());
    let identity=ty::GenericArgs::identity_for_item(tcx,def);
    assert_eq!(identity.len(),1);
    let concrete=tcx.mk_args(&[tcx.types.u64.into()]);
    assert_ne!(identity,concrete);
    let body=tcx.instance_mir(rustc_middle::ty::InstanceKind::Item(def));
    let before=f.def_id().required_consts().expect("metadata");
    let a=original::local(tcx,body,identity);
    let b=original::local(tcx,body,concrete);
    assert!(a && !b,"identity/concrete control");
    assert_eq!(classify_public(tcx,f.def_id(),identity),Some(a));
    assert_eq!(classify_public(tcx,f.def_id(),concrete),Some(b));
    assert_eq!(f.def_id().required_consts(),Some(before));
    println!("CONTEXT_CONTROL\t{}\t{:?}\t{:?}\t{a}\t{b}",f.name(),identity,concrete);
}

fn record_visit<'tcx>(tcx: TyCtxt<'tcx>, def: rustc_hir::def_id::DefId, body: &rustc_middle::mir::Body<'tcx>, args: ty::GenericArgs<'tcx>) {
    let n=body.required_consts().len();
    // Compare complete operands at every visited owner, including excluded intrinsics.
    // Conversion shares rustc_public machinery: this tests forwarding, not semantics.
    let id: DefId=rustc_internal::stable(def);
    let expected: Option<Vec<rustc_public::mir::ConstOperand>>=body.required_consts.as_ref()
        .map(|v|v.iter().map(|op|rustc_internal::stable(op.clone())).collect());
    assert_eq!(id.required_consts(),expected,"eager {}",tcx.def_path_str(def));
    let historic=historical::local(body);
    let current=original::local(tcx,body,args);
    let public=classify_public(tcx,id,args);
    assert_eq!(public,Some(current),"local projection {}",tcx.def_path_str(def));
    record_owner(def,args,current);
    println!("EVOLVE\t{}\t{:?}\t{historic}\t{current}\t{n}",tcx.def_path_str(def),args);

    STATS.with(|s| {
        let mut s=s.borrow_mut();
        s.visits+=1; s.empty+=usize::from(n==0); s.operands+=n;
        s.max_list=s.max_list.max(n);
        s.excluded_intrinsic+=usize::from(tcx.intrinsic(def).is_some_and(|i|i.must_be_overridden));
        s.excluded_trivial+=usize::from(tcx.is_trivial_const(def));
        if tcx.intrinsic(def).is_some_and(|i|i.must_be_overridden) || tcx.is_trivial_const(def) {
            println!("EXCLUSION\t{}\t{n}",tcx.def_path_str(def));
        }
        s.current_len=n; s.current_demand=0;
    });
}
fn record_operand() {
    STATS.with(|s|{let mut s=s.borrow_mut();s.demanded+=1;s.current_demand+=1;});
}
fn record_result(matched:bool) {
    STATS.with(|s|{let mut s=s.borrow_mut();if matched && s.current_demand<s.current_len{s.early+=1;}});
}
fn analyze(tcx:TyCtxt<'_>)->ControlFlow<()> {
    OWNER_VISITS.with(|s|s.borrow_mut().clear());
    let krate=rustc_public::local_crate();
    let mut roots=0;
    for f in krate.fn_defs() {
        let def=rustc_internal::internal(tcx,f.def_id());
        let args=ty::GenericArgs::identity_for_item(tcx,def);
        if !tcx.is_mir_available(def) || !args.has_type_flags(ty::TypeFlags::HAS_TY_PARAM|ty::TypeFlags::HAS_CT_PARAM) {continue;}
        let name=f.name();
        if name=="task_fixture::type_guard" { direct_control(tcx,f); }
        STATS.with(|s|*s.borrow_mut()=Stats::default());
        let prof=profiled::root(tcx,f);
        let stat=STATS.with(|s|std::mem::take(&mut *s.borrow_mut()));
        let a=||original::root(tcx,black_box(f));
        let b=||migrated::root(tcx,black_box(f));
        let old=a();
        assert_eq!(prof,old,"instrumentation changed outcome: {name}");
        // Print original outcome before migration, so any failure remains attributable.
        println!("PROFILE\t{name}\t{old}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}",
            stat.visits,stat.empty,stat.operands,stat.demanded,stat.max_list,
            stat.excluded_intrinsic,stat.excluded_trivial,stat.early);
        let new=b();
        println!("COMPARE\t{name}\t{old}\t{new}");
        assert_eq!(old,new,"metadata-only migration mismatch {name}");
        let historic=old_root::root(tcx,f);
        let historic_migrated=old_migrated::root(tcx,f);
        assert_eq!(historic,historic_migrated,"old migration {name}");
        let oldwalk_new=oldwalk_newlocal::root(tcx,f);
        let newwalk_old=newwalk_oldlocal::root(tcx,f);
        println!("FACTOR\t{name}\t{historic}\t{historic_migrated}\t{oldwalk_new}\t{newwalk_old}\t{old}\t{new}");
        roots+=1;
    }
    report_owners(tcx);
    assert!(roots>0,"no eligible roots");
    println!("COMPLETE\t{roots}");
    ControlFlow::Continue(())
}
fn main(){
    let mut args:Vec<String>=std::env::args().collect();
    assert!(args.len()>2,"pass captured rustc command");
    args.remove(0);
    rustc_public::run_with_tcx!(&args,analyze).expect("callback");
}
