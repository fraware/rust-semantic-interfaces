//! Separate internal-reference comparison; not used by the public consumer.
#![feature(rustc_private)]
extern crate rustc_driver;
extern crate rustc_interface;
extern crate rustc_middle;
extern crate rustc_public;
use rustc_middle::ty::{InstanceKind, TyCtxt};
use rustc_public::{CrateDef, rustc_internal};
use std::ops::ControlFlow;

fn analyze(tcx: TyCtxt<'_>) -> ControlFlow<()> {
    let functions = rustc_public::local_crate().fn_defs();
    for name in ["clean", "direct", "hidden", "wrapper", "type_guard", "absent"] {
        let f = functions.iter().find(|f| {
            let n = f.trimmed_name();
            n == name || n.ends_with(&format!("::{name}"))
        }).expect("fixture function");
        let def = rustc_internal::internal(tcx, f.def_id());
        let reference: Option<Vec<rustc_public::mir::ConstOperand>> = if tcx.is_mir_available(def) {
            tcx.instance_mir(InstanceKind::Item(def)).required_consts.as_ref()
                .map(|list| list.iter().map(|op| rustc_internal::stable(op.clone())).collect())
        } else {
            None
        };
        assert_eq!(f.required_consts(), reference, "{name}");
        println!("E5_ORACLE\t{name}\tmatch");
    }
    ControlFlow::Continue(())
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    assert_eq!(args.len(), 3);
    let compiler_args = vec![
        "rustc".into(), "--crate-type=lib".into(), "--crate-name=e5_fixture".into(),
        "--edition=2021".into(), "--emit=metadata".into(), "--sysroot".into(),
        args[2].clone(), "-Zmir-opt-level=3".into(), args[1].clone(),
    ];
    rustc_public::run_with_tcx!(&compiler_args, analyze).expect("compiler callback");
}
