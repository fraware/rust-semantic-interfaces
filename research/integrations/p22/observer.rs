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

struct Observer;

struct Body<'a, 'tcx> {
    tcx: TyCtxt<'tcx>,
    types: &'tcx TypeckResults<'tcx>,
    env: TypingEnv<'tcx>,
    owner: String,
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
        [loc.sf.name.prefer_local().to_string(), loc.pos.0.to_string(),
         (loc.pos.0 + (span.hi() - span.lo()).0).to_string()]
    }

    fn observe(&mut self, expr: &'tcx Expr<'tcx>) {
        let tcx = self.tcx;
        let (def, args, span, receiver, syntax) = match expr.kind {
            ExprKind::MethodCall(segment, recv, _, _) => {
                let Some(id) = self.types.type_dependent_def_id(expr.hir_id) else { return };
                (id, self.types.node_args(expr.hir_id), segment.ident.span, Some(recv), "dot")
            }
            ExprKind::Call(func, inputs) => {
                let ty::FnDef(id, args) = *self.types.expr_ty(func).kind() else { return };
                if tcx.def_kind(id) != DefKind::AssocFn { return }
                (id, args, func.span, inputs.first(), "associated")
            }
            _ => return,
        };
        let name = tcx.item_name(def).to_string();
        let path = tcx.def_path_str(def);
        let tr = tcx.trait_of_item(def).map(|id| tcx.def_path_str(id)).unwrap_or_default();
        let (dispatch, selected) = match Instance::try_resolve(tcx, self.env, def, args) {
            Ok(Some(i)) => match i.def {
                ty::InstanceKind::Virtual(..) => ("virtual", String::new()),
                ty::InstanceKind::Item(id) => ("item", tcx.def_path_str(id)),
                _ => ("shim", String::new()),
            },
            Ok(None) => ("deferred", String::new()),
            Err(_) => ("unknown", String::new()),
        };
        let adjusted = receiver.map(|e| self.types.expr_ty_adjusted(e).to_string()).unwrap_or_default();
        let mut row = self.location(span.source_callsite()).to_vec();
        row.extend(self.location(span));
        row.extend([self.owner.clone(), name, syntax.into(), path, tr, dispatch.into(), selected,
                    adjusted, span.from_expansion().to_string()]);
        writeln!(self.out, "{}", row.iter().map(|s| escape(s)).collect::<Vec<_>>().join("\t")).unwrap();
    }
}

impl Callbacks for Observer {
    fn after_analysis<'tcx>(&mut self, _: &interface::Compiler, tcx: TyCtxt<'tcx>) -> Compilation {
        let path = std::env::var_os("P22_OUTPUT").expect("set P22_OUTPUT to a fresh file");
        let mut out = BufWriter::new(std::fs::File::create_new(path).unwrap());
        writeln!(out, "file\tlo\thi\torigin\tstart\tend\towner\tmethod\tsyntax\tdeclaration\ttrait\tdispatch\timplementation\treceiver\texpanded").unwrap();
        for owner in tcx.hir_body_owners() {
            let body = tcx.hir_body_owned_by(owner);
            Body { tcx, types: tcx.typeck(owner), env: TypingEnv::post_analysis(tcx, owner),
                   owner: tcx.def_path_str(owner.to_def_id()), out: &mut out }.visit_expr(body.value);
        }
        out.flush().unwrap();
        Compilation::Continue
    }
}

fn main() {
    // Use directly with --sysroot, or as the innermost rustc wrapper.
    let mut args: Vec<_> = std::env::args().collect();
    if std::env::var_os("P22_WRAPPER").is_some() { args.remove(0); }
    rustc_driver::run_compiler(&args, &mut Observer);
}
