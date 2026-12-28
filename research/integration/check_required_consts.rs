//@ run-pass
//@ ignore-stage1
//@ ignore-cross-compile
//@ ignore-remote
//@ edition: 2021
//! Private experimental regression in the shape of the native rustc_public tests.
#![feature(rustc_private)]
extern crate rustc_driver;
extern crate rustc_interface;
extern crate rustc_middle;
extern crate rustc_public;

use rustc_public::{CrateDef, ty::ConstantKind};
use std::ops::ControlFlow;

fn inspect() -> ControlFlow<()> {
    let functions=rustc_public::local_crate().fn_defs();
    for (name, count) in [("clean",0),("direct",1),("hidden",1)] {
        let f=functions.iter().find(|f| f.trimmed_name()==name).expect("function");
        let operands=f.def_id().required_consts().expect("available metadata");
        assert_eq!(operands.len(),count,"{name}");
        assert_eq!(f.def_id().required_consts().as_ref(),Some(&operands));
        for operand in operands {
            let ConstantKind::Unevaluated(key)=operand.const_.kind() else { panic!("expected unevaluated constant"); };
            assert!(!key.args.0.is_empty());
        }
        println!("REGRESSION\t{name}\t{count}");
    }
    let absent=functions.iter().find(|f|f.trimmed_name().ends_with("absent")).expect("method");
    assert!(!absent.has_body());
    assert!(absent.def_id().required_consts().is_none());
    println!("REGRESSION\tabsent\tNone");
    ControlFlow::Continue(())
}
fn main() {
    let path="required_consts_input.rs";
    std::fs::write(path,r#"#![allow(dead_code)]
pub fn clean<const N:usize>() {}
pub fn direct<const N:usize>() { const { assert!(N >= 4); } }
pub fn hidden<const N:usize>() { if false { const { assert!(N >= 4); } } }
pub trait Missing { fn absent(); }
"#).unwrap();
    let mut args=vec!["rustc".to_owned(),"--crate-type=lib".into(),"--edition=2021".into(),
        "--emit=metadata".into(),"-Zmir-opt-level=3".into(),path.into()];
    if let Ok(sysroot)=std::env::var("E7_SYSROOT") {
        args.extend(["--sysroot".into(),sysroot]);
    }
    rustc_public::run!(&args,inspect).unwrap();
}
