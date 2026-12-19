//! Differential test: actual Kani worklist, one extraction call changed.
#![feature(rustc_private)]
#![allow(dead_code)]
extern crate rustc_driver;
extern crate rustc_interface;
extern crate rustc_middle;
extern crate rustc_hir;
extern crate rustc_data_structures;
extern crate rustc_public;
extern crate restricted_consumer;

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

fn record_restricted(owner:DefId,expected:bool) {
    let answer=restricted_consumer::historical(owner);
    println!("RESTRICTED\t{expected}\t{answer:?}");
}
fn old_public_restricted(owner:DefId)->bool {
    use restricted_consumer::Answer;
    match restricted_consumer::historical(owner) {
        Answer::Yes|Answer::Unknown|Answer::Unavailable=>true,
        Answer::No=>false,
    }
}
old_worklist!(old_restricted,"/old-restricted.rs");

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
    record_restricted(id,historic);
    record_context(tcx,id,args,current);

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


worklist!(without_kind, "/without-kind.rs");
worklist!(with_kind, "/with-kind.rs");
worklist!(public_kind, "/public-kind.rs");

#[derive(Default,Clone,Copy)]
struct LocalStats {
    calls:usize, definite_yes:usize, definite_no:usize, unknown:usize,
    unavailable:usize, inline_true:usize,
}
thread_local! { static LOCAL_STATS:std::cell::RefCell<LocalStats>=Default::default(); }


fn local_public_kind<'tcx>(tcx:TyCtxt<'tcx>,def:rustc_hir::def_id::DefId,
    body:&rustc_middle::mir::Body<'tcx>,args:ty::GenericArgs<'tcx>)->bool {
    use restricted_consumer::Answer;
    let owner=rustc_internal::stable(def);
    let context:rustc_public::ty::GenericArgs=rustc_internal::stable(args);
    let observed=restricted_consumer::contextual_with_public_kind(owner,&context);
    let expected=original::local(tcx,body,args);
    assert_eq!(observed,if expected {Answer::Yes}else{Answer::No},
        "public inline kind differs from private classifier for {}",tcx.def_path_str(def));
    println!("PUBLIC_KIND_STEP\t{}\t{expected}",tcx.def_path_str(def));
    matches!(observed,Answer::Yes)
}

fn local_contextual<'tcx>(
    tcx:TyCtxt<'tcx>,
    def:rustc_hir::def_id::DefId,
    body:&rustc_middle::mir::Body<'tcx>,
    args:ty::GenericArgs<'tcx>,
    with_kind:bool,
)->bool {
    use restricted_consumer::Answer;
    let owner=rustc_internal::stable(def);
    let public_args:rustc_public::ty::GenericArgs=rustc_internal::stable(args);
    let facts=if with_kind {
        let list=owner.required_consts().expect("MIR visited and retained metadata required");
        let facts:Vec<bool>=list.iter().map(|operand|{
            let ConstantKind::Unevaluated(uneval)=operand.const_.kind() else {return false;};
            let local=rustc_internal::internal(tcx,uneval.def.def_id());
            tcx.def_kind(local)==rustc_hir::def::DefKind::AnonConst
                && tcx.anon_const_kind(local)==ty::AnonConstKind::NonTypeSystemInline
        }).collect();
        Some(facts)
    } else {None};
    let answer=restricted_consumer::contextual(owner,&public_args,facts.as_deref());
    let reference=original::local(tcx,body,args);
    match answer {
        Answer::Yes=>assert!(reference,"incorrect positive definite answer"),
        Answer::No=>assert!(!reference,"incorrect negative definite answer"),
        Answer::Unknown|Answer::Unavailable=>assert!(!with_kind,"oracle facts failed to resolve local answer"),
    }
    LOCAL_STATS.with(|s|{
        let mut s=s.borrow_mut();
        s.calls+=1;
        s.inline_true+=facts.as_ref().map_or(0,|f|f.iter().filter(|x|**x).count());
        match answer {
            Answer::Yes=>s.definite_yes+=1,
            Answer::No=>s.definite_no+=1,
            Answer::Unknown=>s.unknown+=1,
            Answer::Unavailable=>s.unavailable+=1,
        }
    });
    println!("CONTEXTUAL_STEP\t{}\t{}\t{answer:?}\t{reference}",if with_kind {"with"} else {"without"},tcx.def_path_str(def));
    match answer {Answer::Yes|Answer::Unknown|Answer::Unavailable=>true,Answer::No=>false}
}

fn record_context<'tcx>(tcx:TyCtxt<'tcx>,id:DefId,args:ty::GenericArgs<'tcx>,expected:bool) {
    let public_args:rustc_public::ty::GenericArgs=rustc_internal::stable(args);
    let list=id.required_consts().expect("visited metadata");
    let mut kinds=Vec::new();
    for op in list.iter() {
        if let ConstantKind::Unevaluated(u)=op.const_.kind() {
            let raw=rustc_internal::internal(tcx,&u.args);
            let sub=ty::EarlyBinder::bind(tcx,raw).instantiate(tcx,args).skip_normalization();
            let flags=u8::from(sub.has_type_flags(ty::TypeFlags::HAS_TY_PARAM))+
                2*u8::from(sub.has_type_flags(ty::TypeFlags::HAS_CT_PARAM));
            let def=rustc_internal::internal(tcx,u.def.def_id());
            let inline=tcx.def_kind(def)==rustc_hir::def::DefKind::AnonConst
                && tcx.anon_const_kind(def)==ty::AnonConstKind::NonTypeSystemInline;
            kinds.push(inline);
            let observed=restricted_consumer::substituted_flags(&u.args,&public_args);
            println!("FLAG_RESULT\t{flags}\t{observed:?}");
        } else { kinds.push(false); }
    }
    let no_side=restricted_consumer::contextual(id,&public_args,None);
    let with_side=restricted_consumer::contextual(id,&public_args,Some(&kinds));
    println!("CONTEXT_RESULT\t{expected}\t{no_side:?}\t{with_side:?}");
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
        LOCAL_STATS.with(|s|*s.borrow_mut()=LocalStats::default());
        let conservative=without_kind::root(tcx,f);
        let no_stats=LOCAL_STATS.with(|s|*s.borrow());
        LOCAL_STATS.with(|s|*s.borrow_mut()=LocalStats::default());
        let oracle=with_kind::root(tcx,f);
        let with_stats=LOCAL_STATS.with(|s|*s.borrow());
        assert_eq!(old,oracle,"exact contextual facts changed root {name}");
        let direct_public=public_kind::root(tcx,f);
        assert_eq!(old,direct_public,"public kind prototype differs at root {name}");
        println!("PUBLIC_KIND_ROOT\t{name}\t{old}\t{direct_public}");

        assert!(!old || conservative,"unknown-as-true must preserve positive root {name}");
        assert_eq!(with_stats.unknown+with_stats.unavailable,0);
        println!("WORKLIST_ROOT\t{name}\t{old}\t{conservative}\t{oracle}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}",
            no_stats.calls,no_stats.definite_yes,no_stats.definite_no,
            no_stats.unknown,no_stats.unavailable,
            with_stats.calls,with_stats.definite_yes,with_stats.definite_no,
            with_stats.unknown+with_stats.unavailable);

        let historic=old_root::root(tcx,f);
        let historic_migrated=old_migrated::root(tcx,f);
        let restricted=old_restricted::root(tcx,f);
        println!("RESTRICTED_ROOT\t{name}\t{historic}\t{restricted}");
        assert_eq!(historic,historic_migrated,"old migration {name}");
        let oldwalk_new=oldwalk_newlocal::root(tcx,f);
        let newwalk_old=newwalk_oldlocal::root(tcx,f);
        println!("FACTOR\t{name}\t{historic}\t{historic_migrated}\t{oldwalk_new}\t{newwalk_old}\t{old}\t{new}");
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
