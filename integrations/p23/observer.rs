//! Experimental compiler adapter. TSV fields are percent-escaped UTF-8.
#![feature(rustc_private)]
extern crate rustc_driver;
extern crate rustc_hir;
extern crate rustc_interface;
extern crate rustc_middle;
extern crate rustc_span;

use rustc_driver::{Callbacks, Compilation};
use rustc_hir::{Expr, ExprKind, def::DefKind, intravisit::{self, Visitor}};
use rustc_interface::interface;
use rustc_middle::ty::{self, TyCtxt, TypeckResults, TypingEnv, Instance};
use rustc_span::Span;
use std::io::{BufWriter, Write};

#[cfg(modern)]
type Args<'tcx> = ty::GenericArgs<'tcx>;
#[cfg(not(modern))]
type Args<'tcx> = ty::GenericArgsRef<'tcx>;
struct Observer;

struct Body<'a, 'tcx> {
    tcx: TyCtxt<'tcx>,
    types: &'tcx TypeckResults<'tcx>,
    env: TypingEnv<'tcx>,
    parent: Option<(Args<'tcx>, Span)>,
    methods: &'a [String],
    out: &'a mut BufWriter<std::fs::File>,
}

fn escape(s: &str) -> String {
    s.replace('%', "%25").replace('\t', "%09").replace('\n', "%0A").replace('\r', "%0D")
}

impl<'tcx> Visitor<'tcx> for Body<'_, 'tcx> {
    fn visit_expr(&mut self, expr: &'tcx Expr<'tcx>) {
        self.observe(expr);
        intravisit::walk_expr(self, expr);
    }
}

impl<'tcx> Body<'_, 'tcx> {
    fn location(&self, span: Span) -> [String; 3] {
        let map = self.tcx.sess.source_map();
        let loc = map.lookup_byte_offset(span.lo());
        #[cfg(modern)]
        let file = loc.sf.name.prefer_local_unconditionally().to_string();
        #[cfg(not(modern))]
        let file = loc.sf.name.prefer_local().to_string();
        [file, loc.pos.0.to_string(),
         (loc.pos.0 + (span.hi() - span.lo()).0).to_string()]
    }

    fn anchor(&self, id: rustc_hir::def_id::DefId) -> String {
        if !id.is_local() { return "external".into(); }
        let span = self.tcx.def_span(id);
        if span.from_expansion() || span.is_dummy() { return "?".into(); }
        let [file, lo, hi] = self.location(span);
        if file != "case.rs" { return "?".into(); }
        format!("D{lo}:{hi}")
    }

    fn key(&self, t: ty::Ty<'tcx>) -> String {
        #[cfg(december)]
        let kind = t.kind();
        #[cfg(not(december))]
        let kind = *t.kind();
        match kind {
            ty::Adt(d, args) => format!("{}[{}]", self.anchor(d.did()), self.arguments(args)),
            ty::Uint(ty::UintTy::U8) => "u8".into(),
            ty::Uint(ty::UintTy::U16) => "u16".into(),
            ty::Uint(ty::UintTy::U32) => "u32".into(),
            ty::Uint(ty::UintTy::U64) => "u64".into(),
            ty::Uint(ty::UintTy::Usize) => "usize".into(),
            ty::Array(element, length) => match length.try_to_target_usize(self.tcx) {
                Some(n) => format!("array({};{n})", self.key(element)),
                None => "?".into(),
            },
            ty::Bool => "bool".into(),
            ty::Tuple(args) if args.is_empty() => "unit".into(),
            _ => "?".into(),
        }
    }

    fn arguments(&self, args: Args<'tcx>) -> String {
        args.iter().filter_map(|a| {
            if let Some(t) = a.as_type() { return Some(self.key(t)); }
            a.as_const().map(|c| match c.try_to_target_usize(self.tcx) {
                Some(n) => format!("N{n}"),
                None => "?".into(),
            })
        }).collect::<Vec<_>>().join(",")
    }

    fn observe(&mut self, expr: &'tcx Expr<'tcx>) {
        let tcx = self.tcx;
        let (def, args, span) = match expr.kind {
            ExprKind::MethodCall(segment, _, _, _) => {
                let Some(id) = self.types.type_dependent_def_id(expr.hir_id) else { return };
                (id, self.types.node_args(expr.hir_id), segment.ident.span)
            }
            ExprKind::Call(func, _) => {
                #[cfg(december)]
                let kind = self.types.expr_ty(func).kind();
                #[cfg(not(december))]
                let kind = *self.types.expr_ty(func).kind();
                let ty::FnDef(id, args) = kind else { return };
                #[cfg(modern)]
                let Some(args) = args.no_bound_vars() else { return };
                (id, args, func.span)
            }
            _ => return,
        };
        if !matches!(tcx.def_kind(def), DefKind::AssocFn | DefKind::Fn) { return }
        let name = tcx.item_name(def).to_string();
        if !self.methods.iter().any(|m| m == &name) { return; }
        // Follow at most one call into a local generic function. Only
        // instantiate when its actual arguments are concrete local ADTs.
        let args = match self.parent {
            #[cfg(modern)]
            Some((outer, _)) => match tcx.try_instantiate_and_normalize_erasing_regions(
                outer, TypingEnv::fully_monomorphized(), ty::EarlyBinder::bind(tcx, args)
            ) {
                Ok(normalized) => normalized,
                Err(_) => return,
            },
            #[cfg(not(modern))]
            Some((outer, _)) => ty::EarlyBinder::bind(args).instantiate(tcx, outer),
            None => args,
        };
        let concrete = !args.is_empty() && args.iter().all(|arg|
            arg.as_type().is_some_and(|t| matches!(t.kind(),
                ty::Adt(d, nested) if nested.is_empty() && d.did().is_local())));
        let env = if concrete { TypingEnv::fully_monomorphized() } else { self.env };
        let (dispatch, selected, inst) = match Instance::try_resolve(tcx, env, def, args) {
            Ok(Some(i)) => match i.def {
                ty::InstanceKind::Item(id) => ("item", self.anchor(id), self.arguments(i.args)),
                _ => ("indirect", "?".into(), "?".into()),
            },
            _ => ("deferred", "?".into(), "?".into()),
        };
        let site = self.parent.map_or(span, |(_, call)| call);
        let mut row = self.location(site.source_callsite()).to_vec();
        row.extend(self.location(span));
        row.extend([name, self.anchor(def), dispatch.into(), selected, self.arguments(args),
                    inst, self.key(self.types.expr_ty(expr))]);
        writeln!(self.out, "{}", row.iter().map(|s| escape(s)).collect::<Vec<_>>().join("\t")).unwrap();
        if self.parent.is_none() && concrete && tcx.def_kind(def) == DefKind::Fn
            && def.is_local() && dispatch == "item" && !span.from_expansion() {
            let owner = def.expect_local();
            let body = tcx.hir_body_owned_by(owner);
            Body { tcx, types: tcx.typeck(owner), env: TypingEnv::non_body_analysis(tcx, owner),
                   parent: Some((args, span)), methods: self.methods, out: self.out }
                .visit_expr(body.value);
        }
    }
}

impl Callbacks for Observer {
    fn after_analysis<'tcx>(&mut self, _: &interface::Compiler, tcx: TyCtxt<'tcx>) -> Compilation {
        let path = std::env::var_os("P23_OUTPUT").expect("set P23_OUTPUT to a fresh file");
        let mut out = BufWriter::new(std::fs::File::create_new(path).unwrap());
        writeln!(out, "file\tlo\thi\torigin\tstart\tend\tmethod\tdeclaration\tdispatch\tbody\targs\tinstance\tresult").unwrap();
        let methods: Vec<_> = std::env::var("P23_METHODS").unwrap().split(',').map(str::to_owned).collect();
        for owner in tcx.hir_body_owners() {
            let body = tcx.hir_body_owned_by(owner);
            Body { tcx, types: tcx.typeck(owner), env: TypingEnv::non_body_analysis(tcx, owner),
                   parent: None, methods: &methods, out: &mut out }.visit_expr(body.value);
        }
        out.flush().unwrap();
        Compilation::Continue
    }
}

fn main() {
    // Use directly with --sysroot, or as the innermost rustc wrapper.
    let mut args: Vec<_> = std::env::args().collect();
    if std::env::var_os("P23_WRAPPER").is_some() { args.remove(0); }
    #[cfg(modern)]
    rustc_driver::compiler_entrypoint(&args, &mut Observer);
    #[cfg(not(modern))]
    rustc_driver::run_compiler(&args, &mut Observer);
}
