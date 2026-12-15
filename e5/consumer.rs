//! Analysis callback depends only on public compiler representations and queries.
#![feature(rustc_private)]
extern crate rustc_driver;
extern crate rustc_interface;
extern crate rustc_middle;
extern crate rustc_public;

use rustc_public::{CrateDef, ty::ConstantKind};
use std::ops::ControlFlow;

fn analyze() -> ControlFlow<()> {
    let functions = rustc_public::local_crate().fn_defs();
    for name in ["clean", "direct", "hidden", "wrapper", "type_guard", "absent"] {
        let f = functions.iter().find(|f| {
            let n = f.trimmed_name();
            n == name || n.ends_with(&format!("::{name}"))
        }).expect("fixture function");
        let result = f.required_consts();
        if name == "absent" {
            assert!(!f.has_body());
            assert!(result.is_none());
            println!("E5\t{name}\tunavailable");
            continue;
        }
        let operands = result.expect("list available");
        let again = f.required_consts().expect("repeat available");
        assert_eq!(operands, again);
        let mut unevaluated = 0;
        let mut with_args = 0;
        for operand in &operands {
            if let ConstantKind::Unevaluated(key) = operand.const_.kind() {
                unevaluated += 1;
                with_args += usize::from(!key.args.0.is_empty());
            }
        }
        if name == "clean" { assert!(operands.is_empty()); }
        if matches!(name, "direct" | "hidden" | "type_guard") {
            assert!(unevaluated > 0 && with_args > 0);
        }
        println!("E5\t{name}\t{}\t{unevaluated}\t{with_args}", operands.len());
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
    rustc_public::run!(&compiler_args, analyze).expect("compiler callback");
}
