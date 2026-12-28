//@ run-pass
//@ ignore-stage1
//@ ignore-cross-compile
//@ ignore-remote
//@ edition: 2021
//! Private experimental boundary test. Not an upstream submission.
#![feature(rustc_private)]
extern crate rustc_driver;
extern crate rustc_interface;
extern crate rustc_middle;
extern crate rustc_public;
use rustc_middle::ty::TyCtxt;
use rustc_public::{CrateDef, DefId, rustc_internal};
use std::ops::ControlFlow;

fn inspect(tcx: TyCtxt<'_>) -> ControlFlow<()> {
    let mut count = 0;
    for local in tcx.mir_keys(()).iter() {
        let def = local.to_def_id();
        if tcx.is_trivial_const(def) {
            assert!(tcx.is_mir_available(def));
            let id: DefId = rustc_internal::stable(def);
            assert!(id.required_consts().is_none());
            count += 1;
        }
    }
    assert!(count > 0, "fixture did not exercise trivial constants");
    let fs = rustc_public::local_crate().fn_defs();
    let f = fs.iter().find(|f| f.trimmed_name() == "guarded").unwrap();
    assert!(!f.def_id().required_consts().unwrap().is_empty());
    let f = fs.iter().find(|f| f.trimmed_name() == "clean").unwrap();
    assert_eq!(f.def_id().required_consts(), Some(vec![]));
    ControlFlow::Continue(())
}

fn main() {
    let path = "private_required_consts_boundary_input.rs";
    std::fs::write(path, r#"
#![allow(dead_code)]
pub const A: usize = 4;
pub const B: bool = true;
pub struct Holder;
impl Holder { pub const C: usize = 2; }
pub fn lengths(_: [u8; 4], _: [u8; { 3 }]) {}
pub fn guarded<const N: usize>() { const { assert!(N >= 4); } }
pub fn clean<const N: usize>() {}
"#).unwrap();
    let args = vec!["rustc".to_owned(), "--crate-type=lib".into(), "--edition=2021".into(),
        "--emit=metadata".into(), "-Zmir-opt-level=3".into(), path.into()];
    rustc_public::run_with_tcx!(&args, inspect).unwrap();
}
