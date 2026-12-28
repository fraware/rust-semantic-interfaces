"""Add read-only diagnostic prints to Kani's original trait lookup helpers.

This is a source-grounded follow-up to the independently preserved P6 failure.
The compiler/provider and fixture semantics remain unchanged.
"""
from pathlib import Path
import argparse
import subprocess

from patch_kani import SOURCE_BLOB, TARGET, git

BASE = "    debug!(?name, ?trait_def, \"resolve_in_trait_def_stable\");"
LEGACY = "    let trait_def = tcx.trait_def(trait_id);"

TRACE_BASE = '''    if name.contains("async") {
        for candidate in trait_def.associated_items() {
            eprintln!(
                "P7_STABLE\\\\trequest={name}\\\\tpublic_name={}\\\\tkind={:?}",
                candidate.def_id.name(), candidate.kind
            );
        }
    }'''

TRACE_LEGACY = '''    if name.contains("async") {
        for candidate in tcx.associated_item_def_ids(trait_def.def_id) {
            eprintln!(
                "P7_LEGACY\\\\trequest={name}\\\\ttrait={}\\\\tpath={}\\\\titem_name={}",
                tcx.def_path_str(trait_id),
                tcx.def_path_str(*candidate),
                tcx.item_name(*candidate),
            );
        }
    }'''


def instrument(s: str) -> str:
    """Insert two exact probes and refuse source drift or repeat application."""
    if s.count(BASE) != 1 or s.count(LEGACY) != 1:
        raise ValueError("lookup anchors missing or duplicated")
    if "P7_STABLE" in s or "P7_LEGACY" in s:
        raise ValueError("already instrumented")
    updated = s.replace(BASE, BASE + "\n" + TRACE_BASE, 1)
    updated = updated.replace(LEGACY, LEGACY + "\n" + TRACE_LEGACY, 1)
    if updated == s:
        raise ValueError("no diagnostic change")
    return updated


def apply(repo: Path, expected_commit: str) -> None:
    if git(repo, "rev-parse", "HEAD") != expected_commit:
        raise ValueError("wrong pinned Kani source")
    if git(repo, "rev-parse", f"HEAD:{TARGET}") != SOURCE_BLOB:
        raise ValueError("changed original resolver blob")
    if git(repo, "status", "--porcelain"):
        raise ValueError("unexpected dirty Kani checkout")
    path = repo / TARGET
    if git(repo, "hash-object", TARGET) != SOURCE_BLOB:
        raise ValueError("changed file bytes")
    raw = path.read_bytes()
    if b"\r" in raw:
        raise ValueError("unexpected source newlines")
    output = instrument(raw.decode("utf-8")).encode("utf-8")
    path.write_bytes(output)
    if git(repo, "diff", "--name-only") != TARGET:
        raise ValueError("modified unapproved paths")
    subprocess.run(["git", "-C", str(repo), "diff", "--check"], check=True)
    print(f"P7_SOURCE\\t{expected_commit}\\t{SOURCE_BLOB}\\t{git(repo, 'hash-object', TARGET)}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("repo", type=Path)
    cli.add_argument("commit", type=str)
    args = cli.parse_args()
    apply(args.repo, args.commit)
