"""Use typed public associated-item names, not displayed DefId paths, in Kani.

Private P9 experiment: strict comparison against the already accepted
P8 corrected public-path source, with identical behavior and source pins.
This removes a provider *formatting* dependency from the selected lookup.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import subprocess

from patch_kani import SOURCE_BLOB, TARGET, git
from p8_raw_fix import PROPOSAL, UPSTREAM, PUBLIC_AFTER, render

VALID_PIN = {UPSTREAM, PROPOSAL}
P8_PATH_BLOB = "764d99b132998c06f736558ddece910cf0ccb02f"
IMPORT_BEFORE = (
    "    AssocItem, FnDef, GenericArgKind, GenericArgs, RigidTy, TraitDef, Ty, TyKind,"
)
IMPORT_AFTER = (
    "    AssocConstData, AssocItem, AssocKind, AssocTypeData, FnDef, GenericArgKind,"
    "\n    GenericArgs, RigidTy, TraitDef, Ty, TyKind,"
)
MATCH_AFTER = """.find(|item| {
            // Compare semantic names from typed public associated-item metadata.
            // Source raw spelling is canonicalized at this consumer boundary.
            let queried = name.strip_prefix("r#").unwrap_or(name);
            public_associated_semantic_name(item) == Some(queried)
        })"""
HELPER = """/// Named, user-addressable trait member from the existing typed public API.
/// Exclude anonymous constants and synthetic RPITIT associated types.
fn public_associated_semantic_name(item: &AssocItem) -> Option<&str> {
    match &item.kind {
        AssocKind::Fn { name, .. } => Some(name.as_str()),
        AssocKind::Const { data: AssocConstData::Named(name) } => Some(name.as_str()),
        AssocKind::Type { data: AssocTypeData::Normal(name) } => Some(name.as_str()),
        _ => None,
    }
}

"""
ANCHOR = "fn is_item_name(tcx: TyCtxt, item: DefId, name: &str) -> bool {"


def typed_variant(original: str) -> str:
    """Derive P9 from the source-pinned P8 public implementation."""
    path_variant = render(original, "public")
    if path_variant.count(IMPORT_BEFORE) != 1:
        raise ValueError("pinned public type imports drifted")
    if path_variant.count(PUBLIC_AFTER) != 1:
        raise ValueError("pinned public path-name predicate drifted")
    if path_variant.count(ANCHOR) != 1:
        raise ValueError("insertion point for semantic helper drifted")
    if "fn public_associated_semantic_name(" in path_variant:
        raise ValueError("semantic name helper already present")
    updated = path_variant.replace(IMPORT_BEFORE, IMPORT_AFTER, 1)
    updated = updated.replace(PUBLIC_AFTER, MATCH_AFTER, 1)
    updated = updated.replace(ANCHOR, HELPER + ANCHOR, 1)
    if updated == path_variant or PUBLIC_AFTER in updated:
        raise ValueError("typed-name substitution did not occur")
    if "item.def_id.name()" in updated:
        raise ValueError("remaining public full-definition-name dependency")
    return updated


def apply(repo: Path, expected_commit: str) -> None:
    """Convert only the immediately prior P8 public-path variant."""
    if expected_commit not in VALID_PIN:
        raise ValueError("unregistered Kani source")
    if git(repo, "rev-parse", "HEAD") != expected_commit:
        raise ValueError("wrong Kani revision")
    if git(repo, "rev-parse", f"HEAD:{TARGET}") != SOURCE_BLOB:
        raise ValueError("original compiler resolver source changed")
    if git(repo, "hash-object", TARGET) != P8_PATH_BLOB:
        raise ValueError("P9 must start exactly from the P8 public-path blob")
    if git(repo, "diff", "--name-only") != TARGET:
        raise ValueError("unapproved changes outside the selected source")
    raw = subprocess.check_output(
        ["git", "-C", str(repo), "show", f"HEAD:{TARGET}"]
    )
    if b"\r" in raw:
        raise ValueError("unexpected source newlines")
    original = raw.decode("utf-8")
    if (repo / TARGET).read_bytes() != render(original, "public").encode("utf-8"):
        raise ValueError("modified Kani source not reproducible from original")
    changed = typed_variant(original).encode("utf-8")
    if (repo / TARGET).read_bytes() == changed:
        raise ValueError("no independent P9 change")
    (repo / TARGET).write_bytes(changed)
    if git(repo, "diff", "--name-only") != TARGET:
        raise ValueError("additional source file altered")
    subprocess.run(["git", "-C", str(repo), "diff", "--check"], check=True)
    print(
        f"P9_TYPED_SOURCE\t{expected_commit}\t{SOURCE_BLOB}\t{P8_PATH_BLOB}\t"
        f"{git(repo, 'hash-object', TARGET)}",
        flush=True,
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("repo", type=Path)
    cli.add_argument("kani_commit", type=str)
    arguments = cli.parse_args()
    apply(arguments.repo, arguments.kani_commit)
