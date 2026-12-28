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


// These are explicit hypothetical observation families, not new public APIs.
// Keep ordered descriptors to distinguish information loss from aggregation.
fn record_projections<'tcx>(tcx: TyCtxt<'tcx>, owner: DefId, args: ty::GenericArgs<'tcx>,
    historic: bool, current: bool) {
    let list=owner.required_consts().expect("visited metadata");
    let mut kinds=Vec::new();
    let mut raw_flags=Vec::new();
    let mut raw_inline=Vec::new();
    let mut substituted_flags=Vec::new();
    let mut contextual=Vec::new();
    let mut rebuilt=false;
    let flag_mask=|a: ty::GenericArgs<'tcx>| -> u8 {
        u8::from(a.has_type_flags(ty::TypeFlags::HAS_TY_PARAM)) +
        2*u8::from(a.has_type_flags(ty::TypeFlags::HAS_CT_PARAM))
    };
    for op in list.iter() {
        if let ConstantKind::Unevaluated(u)=op.const_.kind() {
            let def=rustc_internal::internal(tcx,u.def.def_id());
            let raw=rustc_internal::internal(tcx,&u.args);
            let sub=ty::EarlyBinder::bind(tcx,raw).instantiate(tcx,args).skip_normalization();
            let inline=tcx.def_kind(def)==rustc_hir::def::DefKind::AnonConst
                && tcx.anon_const_kind(def)==ty::AnonConstKind::NonTypeSystemInline;
            let r=flag_mask(raw);
            let s=flag_mask(sub);
            let i=u8::from(inline);
            kinds.push(1);
            raw_flags.push(r+1);
            raw_inline.push(1+r+4*i);
            substituted_flags.push(s+1);
            contextual.push(1+s+4*i);
            rebuilt |= if inline {s!=0} else {s&2!=0};
        } else {
            // Collapse all other operand kinds deliberately; zero is distinct from unevaluated.
            kinds.push(0); raw_flags.push(0); raw_inline.push(0);
            substituted_flags.push(0); contextual.push(0);
        }
    }
    assert_eq!(rebuilt,current,"context descriptor decoder");
    let encode=|v:&Vec<u8>| v.iter().map(|x|char::from(b'0'+*x)).collect::<String>();
    println!("PROJECTION\t{historic}\t{current}\t{}\t{}\t{}\t{}\t{}\t{}",
        list.len(),encode(&kinds),encode(&raw_flags),encode(&raw_inline),encode(&substituted_flags),encode(&contextual));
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
use std::hint::black_box;



#[derive(Default)]
struct Stats {
    visits: usize, empty: usize, operands: usize, demanded: usize,
    max_list: usize, excluded_intrinsic: usize, excluded_trivial: usize, early: usize,
    current_len: usize, current_demand: usize,
}
thread_local! { static STATS: std::cell::RefCell<Stats> = Default::default(); }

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
    println!("EVOLVE\t{}\t{:?}\t{historic}\t{current}\t{n}",tcx.def_path_str(def),args);
    record_projections(tcx,id,args,historic,current);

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
    let krate=rustc_public::local_crate();
    let mut roots=0;
    for f in krate.fn_defs() {
        let def=rustc_internal::internal(tcx,f.def_id());
        let args=ty::GenericArgs::identity_for_item(tcx,def);
        if !tcx.is_mir_available(def) || !args.has_type_flags(ty::TypeFlags::HAS_TY_PARAM|ty::TypeFlags::HAS_CT_PARAM) {continue;}
        let name=f.name();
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
        roots+=1;
    }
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
