"""Minimal consumer-side raw-identifier name matching for original and P1 Kani.

This is a private, source-pinned experimental correction to Kani, not a
rustc_public provider API change. All variants derive from the same immutable
original resolver blob, with one shared matching policy.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import subprocess

from patch_kani import SOURCE_BLOB, TARGET, UPSTREAM, git, transform

PROPOSAL = "e5998cb6b4294dc57ae6c0f9fa95474832b7c632"
VALID_KANI = {UPSTREAM, PROPOSAL}

BEFORE = """fn is_item_name(tcx: TyCtxt, item: DefId, name: &str) -> bool {
    let item_path = tcx.def_path_str(item);
    let last = item_path.split("::").last().unwrap();
    last == name
}"""
AFTER = """/// Check Rust identifier spelling for this narrow tool-attribute resolver.
/// A parsed raw identifier r#keyword names the same item as keyword in
/// compiler symbol metadata. Preserve all existing exact-name matches.
fn is_spelling_match(candidate: &str, requested: &str) -> bool {
    if candidate == requested {
        return true;
    }
    requested.strip_prefix("r#").is_some_and(|unescaped| {
        candidate == unescaped || candidate.strip_prefix("r#") == Some(unescaped)
    })
}

fn is_item_name(tcx: TyCtxt, item: DefId, name: &str) -> bool {
    let item_path = tcx.def_path_str(item);
    let last = item_path.split("::").last().unwrap();
    is_spelling_match(last, name)
}"""
PUBLIC_BEFORE = """.find(|item| item.def_id.name().rsplit("::").next() == Some(name))"""
PUBLIC_AFTER = """.find(|item| {
            let full_name = item.def_id.name();
            full_name.rsplit("::").next().is_some_and(|candidate| {
                is_spelling_match(candidate, name)
            })
        })"""


def render(original: str, variant: str) -> str:
    """Derive either controlled arm from identical original source bytes."""
    if variant not in {"original", "public"}:
        raise ValueError(f"unknown Kani variant: {variant}")
    if original.count(BEFORE) != 1:
        raise ValueError("unpatched original name matcher missing or duplicated")
    if original.count("fn is_spelling_match(") != 0:
        raise ValueError("already changed original source")
    changed = transform(original) if variant == "public" else original
    if changed.count(BEFORE) != 1:
        raise ValueError("original name matcher vanished")
    changed = changed.replace(BEFORE, AFTER, 1)
    if variant == "public":
        if changed.count(PUBLIC_BEFORE) != 1:
            raise ValueError("public item name matching block missing or duplicated")
        changed = changed.replace(PUBLIC_BEFORE, PUBLIC_AFTER, 1)
    if "fn is_spelling_match(" not in changed or BEFORE in changed:
        raise ValueError("source correction not applied")
    return changed


def apply(repo: Path, variant: str, expected_commit: str) -> None:
    """Only permit clean baseline or the immediately preceding corrected arm."""
    if expected_commit not in VALID_KANI:
        raise ValueError("unregistered Kani commit")
    if git(repo, "rev-parse", "HEAD") != expected_commit:
        raise ValueError("incorrect Kani checkout")
    if git(repo, "rev-parse", f"HEAD:{TARGET}") != SOURCE_BLOB:
        raise ValueError("pinned resolver blob changed")
    raw = subprocess.check_output(
        ["git", "-C", str(repo), "show", f"HEAD:{TARGET}"]
    )
    if b"\r" in raw:
        raise ValueError("unexpected source newlines")
    original = raw.decode("utf-8")
    before = repo / TARGET
    current = before.read_bytes()
    if variant == "original":
        if git(repo, "status", "--porcelain") or current != raw:
            raise ValueError("original arm does not begin clean")
    else:
        expected_previous = render(original, "original").encode("utf-8")
        if current != expected_previous:
            raise ValueError("public arm not starting from its approved first variant")
        if git(repo, "diff", "--name-only") != TARGET:
            raise ValueError("unapproved changes outside the source file")
    update = render(original, variant).encode("utf-8")
    if update == current:
        raise ValueError("experiment variant did not change")
    before.write_bytes(update)
    if git(repo, "diff", "--name-only") != TARGET:
        raise ValueError("unexpected modified paths")
    subprocess.run(["git", "-C", str(repo), "diff", "--check"], check=True)
    print(
        f"P8_SOURCE\t{expected_commit}\t{variant}\t{SOURCE_BLOB}\t"
        f"{git(repo, 'hash-object', TARGET)}",
        flush=True,
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("repo", type=Path)
    cli.add_argument("variant", choices=("original", "public"))
    cli.add_argument("kani_commit", type=str)
    args = cli.parse_args()
    apply(args.repo, args.variant, args.kani_commit)
