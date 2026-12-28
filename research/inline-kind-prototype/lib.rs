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

use rustc_public::ty::GenericArgs;

// Compute only the type/const parameter presence after simultaneous
// substitution, not a reconstructed type or normalized generic arguments.
struct ContextVisitor<'a> {
    context: Option<&'a GenericArgs>,
    flags: u8,
    remaining: usize,
    depth: usize,
    unknown: bool,
}
impl ContextVisitor<'_> {
    fn enter(&mut self)->ControlFlow<()> {
        if self.remaining==0 || self.depth>=128 {
            self.unknown=true;
            return ControlFlow::Break(());
        }
        self.remaining-=1;
        self.depth+=1;
        ControlFlow::Continue(())
    }
    fn replacement(&mut self,index:u32,kind:u8)->ControlFlow<()> {
        if let Some(ctx)=self.context {
            let Some(arg)=ctx.0.get(index as usize) else {
                self.unknown=true;return ControlFlow::Continue(());
            };
            // Substitution is simultaneous: do not substitute inside the
            // replacement a second time.
            self.context=None;
            let result=match (kind,arg) {
                (1,GenericArgKind::Type(t))=>t.visit(self),
                (2,GenericArgKind::Const(c))=>c.visit(self),
                _=>{self.unknown=true;ControlFlow::Continue(())}
            };
            self.context=Some(ctx);
            result
        } else {
            self.flags|=kind;
            ControlFlow::Continue(())
        }
    }
}
impl Visitor for ContextVisitor<'_> {
    type Break=();
    fn visit_ty(&mut self,t:&Ty)->ControlFlow<()> {
        self.enter()?;
        let r=match t.kind() {
            TyKind::Param(p)=>self.replacement(p.index,1),
            TyKind::RigidTy(RigidTy::Pat(..))=>{self.unknown=true;ControlFlow::Continue(())}
            _=>t.super_visit(self),
        };
        self.depth-=1;
        r
    }
    fn visit_const(&mut self,c:&TyConst)->ControlFlow<()> {
        self.enter()?;
        let r=match c.kind() {
            TyConstKind::Param(p)=>self.replacement(p.index,2),
            _=>c.super_visit(self),
        };
        self.depth-=1;
        r
    }
}
pub fn substituted_flags(raw:&GenericArgs,context:&GenericArgs)->Option<u8> {
    let mut v=ContextVisitor{context:Some(context),flags:0,remaining:100_000,depth:0,unknown:false};
    let stopped=raw.visit(&mut v).is_break();
    if v.unknown || stopped {None} else {Some(v.flags)}
}

// Inline facts are an explicit optional side input, indexed in the order of
// the retained operands. Without this input, a type-only match is unknown.
pub fn contextual(owner:DefId, context:&GenericArgs, inline:Option<&[bool]>)->Answer {
    let Some(list)=owner.required_consts() else {return Answer::Unavailable;};
    if inline.is_some_and(|x|x.len()!=list.len()) {return Answer::Unknown;}
    let mut unknown=false;
    for (i,op) in list.iter().enumerate() {
        let ConstantKind::Unevaluated(u)=op.const_.kind() else {continue;};
        match substituted_flags(&u.args,context) {
            Some(f) if f&2!=0=>return Answer::Yes,
            Some(f) if f&1!=0=>match inline {
                Some(x) if x[i]=>return Answer::Yes,
                Some(_)=>{},
                None=>unknown=true,
            },
            Some(_)=>{},
            None=>unknown=true,
        }
    }
    if unknown {Answer::Unknown} else {Answer::No}
}

/// Experimental typed producer-owned inline-const fact; no privileged consumer query.
/// Distinct from the earlier side-input diagnostic, which exposed this fact only
/// through the internal driver.
pub fn contextual_with_public_kind(owner:DefId, context:&GenericArgs)->Answer {
    let Some(operands)=owner.required_consts() else {return Answer::Unavailable;};
    let facts:Vec<bool>=operands.iter().map(|op|match op.const_.kind() {
        ConstantKind::Unevaluated(u)=>u.def.is_inline_const_block(),
        _=>false,
    }).collect();
    contextual(owner,context,Some(&facts))
}
