"""Privately refactor exactly two Kani trait-item resolution paths.

Checks immutable Git object identities and modifies only the pinned file.
No upstream writes, broad rewrites or hidden fallback.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import subprocess

UPSTREAM = "9bf41c80c4f6aa222b437f0bcf80d15c632b2867"
SOURCE_BLOB = "f596a18456566af93a404c4fd57d439c5d759a06"
TARGET = "kani-compiler/src/kani_middle/resolve.rs"

STABLE_BEFORE = """    trait_def
        .associated_items()
        .into_iter()
        .find(|item| {
            let item_def_id = rustc_internal::internal(tcx, item.def_id.def_id());
            is_item_name(tcx, item_def_id, name)
        })
        .ok_or_else(missing_item_err)"""
STABLE_AFTER = """    trait_def
        .associated_items()
        .into_iter()
        // Public names preserve the raw identifier spelling used by Kani.
        .find(|item| item.def_id.name().rsplit("::").next() == Some(name))
        .ok_or_else(missing_item_err)"""

INTERNAL_BEFORE = """    let missing_item_err =
        || ResolveError::MissingItem { tcx, base: trait_id, unresolved: name.to_string() };
    let trait_def = tcx.trait_def(trait_id);
    // Look for the given name in the list of associated items for the trait definition.
    tcx.associated_item_def_ids(trait_def.def_id)
        .iter()
        .copied()
        .find(|item| is_item_name(tcx, *item, name))
        .ok_or_else(missing_item_err)"""
INTERNAL_AFTER = """    // Retain internal conversion only after a public lookup selected an item.
    let public_trait = TraitDef(rustc_internal::stable(trait_id));
    let selected = resolve_in_trait_def_stable(tcx, public_trait, name)?;
    Ok(rustc_internal::internal(tcx, selected.def_id.def_id()))"""


def transform(source: str) -> str:
    """Replace two exact blocks; reject drift, duplicates and repeat application."""
    if source.count(STABLE_BEFORE) != 1:
        raise ValueError("stable lookup block missing or duplicated")
    if source.count(INTERNAL_BEFORE) != 1:
        raise ValueError("internal lookup block missing or duplicated")
    if source.count("use rustc_public::CrateDef;") != 1:
        raise ValueError("public naming trait not imported exactly once")
    if "    AssocItem, FnDef, GenericArgKind, GenericArgs, RigidTy, TraitDef, Ty, TyKind," not in source:
        raise ValueError("public TraitDef import changed")
    result = source.replace(STABLE_BEFORE, STABLE_AFTER, 1)
    result = result.replace(INTERNAL_BEFORE, INTERNAL_AFTER, 1)
    assert STABLE_BEFORE not in result and INTERNAL_BEFORE not in result
    return result


def git(repo: Path, *args: str) -> str:
    """Run read-only git queries, propagating errors."""
    return subprocess.check_output(
        ["git", "-C", str(repo), "--no-replace-objects", *args], text=True
    ).strip()


def patch(repo: Path) -> tuple[str, str]:
    """Modify the only tracked target in an exact, clean Kani checkout."""
    if git(repo, "rev-parse", "HEAD") != UPSTREAM:
        raise ValueError("wrong Kani commit")
    if git(repo, "rev-parse", f"HEAD:{TARGET}") != SOURCE_BLOB:
        raise ValueError("pinned source identity changed")
    if git(repo, "status", "--porcelain"):
        raise ValueError("Kani checkout has pre-existing changes")
    path = repo / TARGET
    if git(repo, "hash-object", TARGET) != SOURCE_BLOB:
        raise ValueError("working source differs from pinned blob")
    original = path.read_bytes()
    if b"\r" in original:
        raise ValueError("unexpected source newline representation")
    updated = transform(original.decode("utf-8")).encode("utf-8")
    if updated == original:
        raise ValueError("no refactor occurred")
    path.write_bytes(updated)
    if git(repo, "diff", "--name-only") != TARGET:
        raise ValueError("changed paths outside selected source")
    subprocess.run(["git", "-C", str(repo), "diff", "--check"], check=True)
    return SOURCE_BLOB, git(repo, "hash-object", TARGET)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("kani", type=Path)
    args = cli.parse_args()
    before, after = patch(args.kani)
    print(f"KANI_TRAIT_REFACTOR\t{UPSTREAM}\t{before}\t{after}")
