//! E4 read-only feasibility test: project internal required constants into existing public types.
#![feature(rustc_private)]
extern crate rustc_driver;
extern crate rustc_interface;
extern crate rustc_middle;
extern crate rustc_public;

use rustc_middle::ty::{InstanceKind, TyCtxt};
use rustc_public::mir::{ConstOperand, visit::{Location, MirVisitor}};
use rustc_public::ty::{ConstantKind, UnevaluatedConst};
use rustc_public::{CrateDef, rustc_internal};
use std::ops::ControlFlow;

#[derive(Default)]
struct Observed {
    unevaluated: Vec<UnevaluatedConst>,
}

impl MirVisitor for Observed {
    fn visit_const_operand(&mut self, constant: &ConstOperand, location: Location) {
        if let ConstantKind::Unevaluated(key) = constant.const_.kind() {
            self.unevaluated.push(key.clone());
        }
        self.super_const_operand(constant, location);
    }
}

// Candidate adapter: existing public representation; no solver or const evaluation.
// The Option distinguishes an unavailable list from a known empty list.
fn project_required(tcx: TyCtxt<'_>, function: rustc_public::ty::FnDef) -> Option<Vec<ConstOperand>> {
    let def = rustc_internal::internal(tcx, function.def_id());
    let body = tcx.instance_mir(InstanceKind::Item(def));
    body.required_consts.as_ref().map(|list| {
        list.iter().map(|op| rustc_internal::stable(op.clone())).collect()
    })
}

fn analyze(tcx: TyCtxt<'_>) -> ControlFlow<()> {
    let functions = rustc_public::local_crate().fn_defs();
    for name in ["clean", "direct", "hidden", "wrapper", "type_guard"] {
        let function = *functions.iter().find(|f| f.trimmed_name() == name).expect("fixture function");
        let body = function.body().expect("public MIR");
        let mut observed = Observed::default();
        observed.visit_body(&body);
        let projected = project_required(tcx, function).expect("required list available");
        let mut required_unevaluated = 0;
        let mut missing = 0;
        let mut nonempty_args = 0;
        let mut distinct_spans = 0;
        for op in &projected {
            // A span handle and identity are retained, not a durable external identifier.
            if op.span != body.span { distinct_spans += 1; }
            if let ConstantKind::Unevaluated(key) = op.const_.kind() {
                required_unevaluated += 1;
                if !key.args.0.is_empty() { nonempty_args += 1; }
                if !observed.unevaluated.contains(key) { missing += 1; }
                eprintln!("REQUIRED {name}: {key:?}, span={:?}", op.span);
            }
        }
        println!("E4\t{name}\t{}\t{}\t{required_unevaluated}\t{missing}\t{nonempty_args}\t{distinct_spans}",
            projected.len(), observed.unevaluated.len());
    }
    ControlFlow::Continue(())
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    assert_eq!(args.len(), 3, "usage: driver FIXTURE SYSROOT");
    let compiler_args = vec![
        "rustc".into(), "--crate-type=lib".into(), "--crate-name=e4_fixture".into(),
        "--edition=2021".into(), "--emit=metadata".into(), "--sysroot".into(),
        args[2].clone(), "-Zmir-opt-level=3".into(), args[1].clone(),
    ];
    rustc_public::run_with_tcx!(&compiler_args, analyze).expect("compiler callback");
}
