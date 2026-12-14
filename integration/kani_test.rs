
// Private integration test: exercise the actual in-tree Kani worklist.
#[cfg(test)]
mod private_required_constants_integration {
    use super::*;
    use std::ops::ControlFlow;

    fn inspect(tcx: TyCtxt<'_>) -> ControlFlow<()> {
        let functions=rustc_public::local_crate().fn_defs();
        for (name, expected) in [
            ("clean",false),("direct",true),("hidden",true),("wrapper",true),
            ("type_guard",true),("nested",true),("closure_guard",true),
            ("closure_clean",false),("async_guard",true),("async_clean",false),
            ("copy_forward",false),
        ] {
            let f=*functions.iter().find(|f| f.trimmed_name()==name).expect("fixture function");
            let actual=has_generic_const_precondition(tcx,f);
            println!("IN_TREE\t{name}\t{actual}");
            assert_eq!(actual,expected,"{name}");
        }
        ControlFlow::Continue(())
    }

    #[test]
    fn e7_required_constants_in_tree() {
        let path=std::env::var("E7_FIXTURE").expect("fixture");
        let sysroot=std::env::var("E7_SYSROOT").expect("sysroot");
        let out=tempfile::tempdir().expect("tempdir");
        let level=std::env::var("E7_MIR_OPT").expect("MIR level");
        let args=vec!["rustc".to_owned(),"--crate-type=lib".into(),"--edition=2021".into(),
            "--emit=metadata".into(),format!("-Zmir-opt-level={level}"),"--sysroot".into(),
            sysroot,"--out-dir".into(),out.path().to_str().unwrap().into(),path];
        rustc_public::run_with_tcx!(&args,inspect).unwrap();
    }
}
