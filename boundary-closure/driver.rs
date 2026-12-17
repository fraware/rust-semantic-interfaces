//! Private differential boundary audit of session-valid item handles.
#![feature(rustc_private)]
extern crate rustc_driver;
extern crate rustc_interface;
extern crate rustc_middle;
extern crate rustc_public;
use rustc_middle::ty::{self, TyCtxt};
use rustc_public::{CrateDef, DefId, rustc_internal};
use std::ops::ControlFlow;

fn inspect_item(tcx: TyCtxt<'_>, id: DefId, group: &str) -> Option<usize> {
    let def = rustc_internal::internal(tcx, id);
    let available = tcx.is_mir_available(def);
    let trivial = available && tcx.is_trivial_const(def);
    let actual = id.required_consts();
    let expected: Option<Vec<rustc_public::mir::ConstOperand>> = if available && !trivial {
        tcx.instance_mir(ty::InstanceKind::Item(def)).required_consts.as_ref()
            .map(|list| list.iter().map(|operand| rustc_internal::stable(operand.clone())).collect())
    } else {
        None
    };
    assert_eq!(actual, expected, "{} {}", group, tcx.def_path_str(def));
    assert_eq!(id.required_consts(), actual, "repeat {}", tcx.def_path_str(def));
    let state = match &actual {
        None if !available => "no-mir",
        None if trivial => "trivial",
        None => "uncomputed",
        Some(v) if v.is_empty() => "empty",
        Some(_) => "nonempty",
    };
    println!("ITEM\t{group}\t{:?}\t{}\t{available}\t{trivial}\t{state}\t{}",
        tcx.def_kind(def), tcx.def_path_str(def), actual.as_ref().map_or(0, Vec::len));
    actual.map(|v| v.len())
}

fn inspect(tcx: TyCtxt<'_>) -> ControlFlow<()> {
    let mut constructors = 0;
    let mut trivial = 0;
    let mut local = 0;
    for key in tcx.mir_keys(()).iter() {
        let def = key.to_def_id();
        let id: DefId = rustc_internal::stable(def);
        let got = inspect_item(tcx, id, "local");
        if tcx.is_constructor(def) {
            assert_eq!(got, Some(0), "generated constructor");
            constructors += 1;
        }
        if tcx.is_trivial_const(def) {
            assert_eq!(got, None, "trivial const");
            trivial += 1;
        }
        local += 1;
    }
    assert!(constructors >= 2 && trivial > 0 && local > 0);
    let functions = rustc_public::local_crate().fn_defs();
    for (name, expected) in [("clean", Some(0)), ("guarded", Some(1)), ("absent", None)] {
        let f = functions.iter().find(|f| f.trimmed_name() == name || f.trimmed_name().ends_with(&format!("::{name}"))).expect(name);
        assert_eq!(inspect_item(tcx, f.def_id(), "named"), expected);
        if name == "absent" { assert!(!f.has_body()); }
    }
    let dep = rustc_public::external_crates().into_iter().find(|c| c.name == "a3_dep").expect("dependency");
    let fs = dep.fn_defs();
    for (name, expected) in [("dep_clean", Some(0)), ("dep_guarded", Some(1)), ("dep_absent", None)] {
        let f = fs.iter().find(|f| f.trimmed_name() == name || f.trimmed_name().ends_with(&format!("::{name}"))).expect(name);
        assert_eq!(inspect_item(tcx, f.def_id(), "external"), expected);
    }
    let adt = dep.adts().into_iter().find(|a| a.trimmed_name().ends_with("DepTuple")).expect("ADT");
    assert_eq!(inspect_item(tcx, adt.def_id(), "non-body"), None);
    let core = rustc_public::external_crates().into_iter().find(|c| c.name == "core").expect("core");
    // Enumerate the entire exported core function catalog before choosing any
    // cases. The upstream 7d1f0a94 change removes fake MIR from external metadata.
    let pin = std::env::var("COMPILER_PIN").expect("pinned compiler");
    let mut intrinsic_total = 0;
    let mut intrinsic_available = 0;
    let mut intrinsic_trivial = 0;
    for f in core.fn_defs() {
        let def = rustc_internal::internal(tcx, f.def_id());
        if !tcx.intrinsic(def).is_some_and(|i| i.must_be_overridden) { continue; }
        intrinsic_total += 1;
        let available = tcx.is_mir_available(def);
        let is_trivial = available && tcx.is_trivial_const(def);
        intrinsic_available += usize::from(available);
        intrinsic_trivial += usize::from(is_trivial);
        assert!(!f.has_body(), "executable-body policy changed");
        // Exercise the guard for unavailable items too; never query their internal body.
        let result = inspect_item(tcx, f.def_id(), "intrinsic");
        if !available || is_trivial { assert_eq!(result, None); }
    }
    assert!(intrinsic_total > 0, "missing intrinsic catalog");
    match pin.as_str() {
        "137d1d49458b73b7b85d2c1599d8730886d65e47" => {
            assert!(intrinsic_available >= 8, "expected historical placeholder metadata");
        }
        "a27f10be2667d9e20097e243fd5e9c25c6b5c7fe" => {
            assert_eq!(intrinsic_available, 0, "upstream no-placeholder metadata rule");
        }
        _ => panic!("unregistered compiler pin {pin}"),
    }
    println!("INTRINSICS\t{intrinsic_total}\t{intrinsic_available}\t{intrinsic_trivial}");
    println!("COMPLETE\t{local}\t{constructors}\t{trivial}\t{intrinsic_total}");
    ControlFlow::Continue(())
}

fn main() {
    let a: Vec<String> = std::env::args().collect();
    assert_eq!(a.len(), 6, "fixture sysroot dep mir-opt output");
    let args = vec!["rustc".into(), "--crate-type=lib".into(), "--crate-name=a3_fixture".into(),
        "--edition=2021".into(), "--emit=metadata".into(), "--sysroot".into(), a[2].clone(),
        "--extern".into(), format!("a3_dep={}", a[3]), format!("-Zmir-opt-level={}", a[4]),
        "--out-dir".into(), a[5].clone(), a[1].clone()];
    rustc_public::run_with_tcx!(&args, inspect).expect("callback");
}
