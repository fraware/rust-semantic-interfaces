//! Differential reference driver; the restricted client never imports this crate.
//! This reference implements the source predicate used by pinned Kani.
#![feature(rustc_private)]
extern crate rustc_driver;
extern crate rustc_interface;
extern crate rustc_middle;
extern crate rustc_public;
extern crate restricted_trait_lookup;

use rustc_middle::ty::TyCtxt;
use rustc_public::{CrateDef, rustc_internal};
use restricted_trait_lookup::{lookup, Lookup};
use std::ops::ControlFlow;

const QUERIES: &[&str] = &[
    "execute", "generic", "LIMIT", "Output", "Value",
    "transform", "async", "r#async", "café", "absent",
    "next", "Item", "size_hint", "nth",
];

fn analyze(tcx: TyCtxt<'_>) -> ControlFlow<()> {
    let mut traits = 0usize;
    let mut external = 0usize;
    let mut comparisons = 0usize;
    let mut divergent = 0usize;
    let mut ambiguities = 0usize;
    let mut found = 0usize;
    let mut missing = 0usize;
    let mut synthetic = 0usize;
    let mut typed_differences = 0usize;
    let mut locals_found = [false; 4];

    for trait_def in rustc_public::local_crate().trait_decls().into_iter().chain(
        rustc_public::find_crates("core").into_iter()
            .flat_map(|krate| krate.trait_decls())
    ) {
        let path = trait_def.name();
        let kind = if path.ends_with("::Alpha") && path.contains("trait_fixture") {
            locals_found[0] = true; "local"
        } else if path.ends_with("::Beta") && path.contains("trait_fixture") {
            locals_found[1] = true; "local"
        } else if path.ends_with("::Empty") && path.contains("trait_fixture") {
            locals_found[2] = true; "local"
        } else if path.ends_with("::Parametric") && path.contains("trait_fixture") {
            locals_found[3] = true; "local"
        } else if path.ends_with("::Iterator") && trait_def.krate().name == "core" {
            external += 1; "external"
        } else {
            continue;
        };
        traits += 1;
        let trait_internal = rustc_internal::internal(tcx, trait_def.def_id());
        let internal_items = tcx.associated_item_def_ids(trait_internal);
        let public_items = trait_def.associated_items();
        synthetic += public_items.iter()
            .filter(|item| restricted_trait_lookup::declared_name(item).is_none())
            .count();

        for &name in QUERIES {
            let expected = internal_items.iter().copied().find(|id| {
                tcx.def_path_str(*id).split("::").last() == Some(name)
            });
            let typed_target = public_items.iter()
                .find(|item| restricted_trait_lookup::declared_name(item) == Some(name))
                .map(|item| rustc_internal::internal(tcx, item.def_id.def_id()));
            if typed_target != expected {
                typed_differences += 1;
                println!("TYPED_DIFFERENCE\t{path}\t{name}");
            }
            let (actual, ambiguous) = match lookup(trait_def, name) {
                Lookup::Missing => {
                    missing += 1;
                    (None, false)
                }
                Lookup::Found(item) => {
                    found += 1;
                    (Some(rustc_internal::internal(tcx, item.def_id.def_id())), false)
                }
                Lookup::Ambiguous(items) => {
                    ambiguities += 1;
                    println!("AMBIGUOUS\t{path}\t{name}\t{}", items.len());
                    (None, true)
                }
            };
            let equal = !ambiguous && actual == expected;
            divergent += usize::from(!equal);
            comparisons += 1;
            println!(
                "CASE\t{kind}\t{path}\t{name}\t{}\t{}\t{equal}",
                expected.map(|id| tcx.def_path_str(id)).unwrap_or_default(),
                actual.map(|id| tcx.def_path_str(id)).unwrap_or_default(),
            );
        }
        println!(
            "TRAIT\t{kind}\t{path}\t{}\t{}",
            internal_items.len(),
            public_items.len(),
        );
    }

    println!("CORE_CRATES\t{}", rustc_public::find_crates("core").len());
    println!(
        "SUMMARY\t{traits}\t{external}\t{comparisons}\t{divergent}\t{ambiguities}\t{found}\t{missing}\t{synthetic}"
    );
    println!("TYPED_DIFFERENCES\t{typed_differences}");
    assert!(locals_found.iter().all(|present| *present), "missing fixture trait");
    assert!(external > 0, "missing external core::iter::Iterator");
    assert!(comparisons >= 70, "insufficient comparisons");
    assert_eq!(divergent, 0, "reference mismatch");
    assert_eq!(ambiguities, 0, "ambiguous lookup");
    assert!(found > 0 && missing > 0, "positive and negative controls required");
    ControlFlow::Continue(())
}

fn main() {
    let mut args: Vec<String> = std::env::args().collect();
    assert!(args.len() > 2, "supply rustc command and fixture");
    args.remove(0);
    rustc_public::run_with_tcx!(&args, analyze).expect("compiler callback");
}
