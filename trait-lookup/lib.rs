//! Public-only trait lookup under a fixed compiler session.
//!
//! The input is a trait handle and a member spelling. The caller retains
//! responsibility for path parsing, implementation selection and diagnostics.
#![feature(rustc_private)]
extern crate rustc_public;
use rustc_public::CrateDef;
use rustc_public::ty::{AssocConstData, AssocItem, AssocKind, AssocTypeData, TraitDef};

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum Lookup {
    Missing,
    Found(AssocItem),
    Ambiguous(Vec<AssocItem>),
}

/// Return a member name only when the public representation declares one.
/// Anonymous constants and synthetic RPITIT associated types have no such name.
pub fn declared_name(item: &AssocItem) -> Option<&str> {
    match &item.kind {
        AssocKind::Fn { name, .. } => Some(name.as_str()),
        AssocKind::Const { data: AssocConstData::Named(name) } => Some(name.as_str()),
        AssocKind::Type { data: AssocTypeData::Normal(name) } => Some(name.as_str()),
        _ => None,
    }
}

/// Preserve Kani-compatible path spelling, including raw identifiers, and report ambiguity.
/// The returned handles are meaningful only in the current compiler session.
pub fn lookup(trait_def: TraitDef, spelling: &str) -> Lookup {
    let mut matched = trait_def.associated_items().into_iter()
        .filter(|item| {
            // Typed names erase raw-identifier syntax (r#keyword).
            // Use the existing public definition name for Kani-compatible spelling.
            declared_name(item).is_some()
                && item.def_id.name().rsplit("::").next() == Some(spelling)
        });
    match matched.next() {
        None => Lookup::Missing,
        Some(first) => match matched.next() {
            None => Lookup::Found(first),
            Some(second) => {
                let mut all = vec![first, second];
                all.extend(matched);
                Lookup::Ambiguous(all)
            }
        },
    }
}
