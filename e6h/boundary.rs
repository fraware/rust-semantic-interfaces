//! Do not query internal MIR for trivial constants.
#![feature(rustc_private)]
extern crate rustc_driver;
extern crate rustc_interface;
extern crate rustc_middle;
extern crate rustc_public;
use rustc_middle::ty::TyCtxt;
use rustc_public::{CrateDef, DefId, rustc_internal};
use std::ops::ControlFlow;
fn analyze(tcx:TyCtxt<'_>)->ControlFlow<()> {
    let mut trivial=0;
    for local in tcx.mir_keys(()).iter() {
        let def=local.to_def_id();
        if !tcx.is_trivial_const(def) {continue;}
        let id:DefId=rustc_internal::stable(def);
        assert!(id.required_consts().is_none());
        assert!(id.required_consts_iter().is_none());
        println!("TRIVIAL\t{}\t{}\tunavailable",tcx.def_path_str(def),tcx.is_mir_available(def));
        trivial+=1;
    }
    assert!(trivial>0,"fixture did not exercise trivial-const exclusion");
    let fs=rustc_public::local_crate().fn_defs();
    let missing=fs.iter().find(|f|f.trimmed_name().ends_with("absent")).expect("bodyless");
    assert!(missing.def_id().required_consts().is_none());
    assert!(missing.def_id().required_consts_iter().is_none());
    let guarded=fs.iter().find(|f|f.trimmed_name()=="guarded").expect("guarded");
    let eager=guarded.def_id().required_consts().expect("available");
    assert!(!eager.is_empty());
    assert_eq!(guarded.def_id().required_consts_iter().unwrap().collect::<Vec<_>>(),eager);
    println!("BOUNDARY\t{trivial}\t1\t1");
    ControlFlow::Continue(())
}
fn main(){
    let args:Vec<String>=std::env::args().collect();
    assert_eq!(args.len(),3);
    let compiler_args=vec!["rustc".into(),"--crate-type=lib".into(),"--crate-name=e6h_boundary".into(),"--edition=2021".into(),"--emit=metadata".into(),"--sysroot".into(),args[2].clone(),"-Zmir-opt-level=3".into(),args[1].clone()];
    rustc_public::run_with_tcx!(&compiler_args,analyze).expect("callback");
}
