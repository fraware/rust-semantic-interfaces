//! Static call inventory for the pinned 2025 nightlies. No method allowlist.
#![feature(rustc_private)]
extern crate rustc_driver;
extern crate rustc_hir;
extern crate rustc_interface;
extern crate rustc_middle;
extern crate rustc_span;

use rustc_driver::{Callbacks, Compilation};
use rustc_hir::{def::DefKind, def_id::DefId, intravisit::{self, Visitor}, Expr, ExprKind};
use rustc_middle::ty::{self, TyCtxt, TypeckResults, TypingEnv, Instance};
use std::io::{BufWriter, Write};

struct Inventory;
struct Body<'a, 'tcx> {
    tcx: TyCtxt<'tcx>,
    types: &'tcx TypeckResults<'tcx>,
    env: TypingEnv<'tcx>,
    caller: String,
    out: &'a mut BufWriter<std::fs::File>,
}

// Encode only named owners. Inherent impl ordinals are compiler-local.
// Use the nominal Self definition instead. Unnamed owners stay unresolved.
fn key(tcx: TyCtxt<'_>, id: DefId) -> String {
    let mut parts = vec![];
    let mut current = id;
    while let Some(parent) = tcx.opt_parent(current) {
        match tcx.def_kind(current) {
            DefKind::Impl { .. } => {
                let self_ty = tcx.type_of(current).instantiate_identity();
                let ty::Adt(d, _) = self_ty.kind() else { return "?".into() };
                let receiver = key(tcx, d.did());
                let interface = tcx.impl_trait_ref(current)
                    .map(|r| key(tcx, r.instantiate_identity().def_id))
                    .unwrap_or_else(|| "inherent".into());
                parts.push(format!("impl({interface},{receiver})"));
                break;
            }
            DefKind::Mod | DefKind::Trait | DefKind::Struct | DefKind::Enum |
            DefKind::Union | DefKind::Fn | DefKind::AssocFn | DefKind::Const |
            DefKind::Static { .. } => {
                let Some(name) = tcx.def_key(current).disambiguated_data.data.get_opt_name()
                    else { return "?".into() };
                parts.push(format!("{:?}={}", tcx.def_kind(current), name));
            }
            _ => return "?".into(),
        }
        current = parent;
    }
    parts.push(tcx.crate_name(id.krate).to_string());
    parts.reverse();
    parts.join("/")
}

impl<'tcx> Visitor<'tcx> for Body<'_, 'tcx> {
    fn visit_expr(&mut self, expr: &'tcx Expr<'tcx>) {
        self.record(expr);
        intravisit::walk_expr(self, expr);
    }
}

impl<'tcx> Body<'_, 'tcx> {
    fn record(&mut self, expr: &'tcx Expr<'tcx>) {
        let tcx = self.tcx;
        let (def, args, span) = match expr.kind {
            ExprKind::MethodCall(segment, _, _, _) => {
                let Some(id) = self.types.type_dependent_def_id(expr.hir_id) else { return };
                (id, self.types.node_args(expr.hir_id), segment.ident.span)
            }
            ExprKind::Call(func, _) => {
                let ty::FnDef(id, args) = *self.types.expr_ty(func).kind() else { return };
                (id, args, func.span)
            }
            _ => return,
        };
        if !matches!(tcx.def_kind(def), DefKind::AssocFn | DefKind::Fn) { return }
        let source = tcx.sess.source_map();
        let loc = source.lookup_char_pos(span.source_callsite().lo());
        let target = match Instance::try_resolve(tcx, self.env, def, args) {
            Ok(Some(i)) => match i.def {
                ty::InstanceKind::Item(id) => key(tcx, id),
                _ => "?".into(),
            },
            _ => "?".into(),
        };
        let fields = [loc.file.name.prefer_local().to_string(), loc.line.to_string(),
            loc.col.0.to_string(), self.caller.clone(), tcx.item_name(def).to_string(),
            key(tcx, def), target, span.from_expansion().to_string()];
        if fields.iter().all(|s| !s.contains(['\n','\r','\t'])) {
            writeln!(self.out, "{}", fields.join("\t")).unwrap();
        }
    }
}

impl Callbacks for Inventory {
    fn after_analysis<'tcx>(&mut self, _: &rustc_interface::interface::Compiler,
                            tcx: TyCtxt<'tcx>) -> Compilation {
        let file = std::fs::File::create_new(std::env::var_os("P24_OUTPUT").unwrap()).unwrap();
        let mut out = BufWriter::new(file);
        writeln!(out,"file\tline\tcolumn\tcaller\tname\tdeclaration\tbody\tmacro").unwrap();
        for owner in tcx.hir_body_owners() {
            if !matches!(tcx.def_kind(owner), DefKind::Fn | DefKind::AssocFn) { continue }
            let body = tcx.hir_body_owned_by(owner);
            Body { tcx, types: tcx.typeck(owner), env: TypingEnv::non_body_analysis(tcx, owner),
                   caller: key(tcx, owner.to_def_id()), out: &mut out }.visit_expr(body.value);
        }
        out.flush().unwrap();
        Compilation::Continue
    }
}

fn main() {
    let args: Vec<_> = std::env::args().collect();
    rustc_driver::run_compiler(&args, &mut Inventory);
}
