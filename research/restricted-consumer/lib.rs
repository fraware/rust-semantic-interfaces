//! Restricted local historical predicate using typed public values only.
//! No internal conversion, context, query, debug parsing or owner-name lookup.
#![feature(rustc_private)]
extern crate rustc_public;
use rustc_public::{DefId,ty::{ConstantKind,GenericArgKind,Ty,TyConst,TyConstKind,TyKind,RigidTy,Region,RegionKind},
    visitor::{Visitable,Visitor}};
use std::ops::ControlFlow;

#[derive(Clone,Copy,Debug,Eq,PartialEq)]
pub enum Answer { Yes, No, Unknown, Unavailable }

struct ParamVisitor { remaining:usize, unknown:bool }
impl ParamVisitor {
    fn charge(&mut self)->ControlFlow<()> {
        if self.remaining==0 {self.unknown=true;ControlFlow::Break(())}
        else {self.remaining-=1;ControlFlow::Continue(())}
    }
}
impl Visitor for ParamVisitor {
    type Break=();
    fn visit_ty(&mut self,t:&Ty)->ControlFlow<()> {
        self.charge()?;
        match t.kind() {
            TyKind::Param(_)=>return ControlFlow::Break(()),
            // The public visitor omits range-pattern operands. Fail closed
            // rather than claim exhaustive internal TypeFlags equivalence.
            TyKind::RigidTy(RigidTy::Pat(..))=>{self.unknown=true;return ControlFlow::Continue(());}
            _=>{}
        }
        t.super_visit(self)
    }
    fn visit_const(&mut self,c:&TyConst)->ControlFlow<()> {
        self.charge()?;
        if matches!(c.kind(),TyConstKind::Param(_)) {return ControlFlow::Break(());}
        c.super_visit(self)
    }
    fn visit_reg(&mut self,r:&Region)->ControlFlow<()> {
        self.charge()?;
        if matches!(r.kind,RegionKind::ReEarlyParam(_)) {return ControlFlow::Break(());}
        r.super_visit(self)
    }
}
pub fn historical(owner:DefId)->Answer {
    let Some(list)=owner.required_consts() else {return Answer::Unavailable;};
    let mut unknown=false;
    for op in list {
        let ConstantKind::Unevaluated(u)=op.const_.kind() else {continue;};
        // The historical predicate restricts the *outer* argument to const.
        // Its has_param tests all parameter kinds inside that constant.
        for a in &u.args.0 {
            let GenericArgKind::Const(c)=a else {continue;};
            let mut v=ParamVisitor{remaining:100_000,unknown:false};
            let found=c.visit(&mut v).is_break();
            if found && v.remaining>0 {return Answer::Yes;}
            unknown|=v.unknown || found;
        }
    }
    if unknown {Answer::Unknown} else {Answer::No}
}
