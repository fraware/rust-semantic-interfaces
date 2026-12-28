"""Apply unchanged P1 two-site transformation to pinned proposed Kani #5344.

The source file is byte-identical across the proposed Kani upgrade, but
commit identity is different. Preserve that distinction explicitly.
"""
from pathlib import Path
import argparse
import subprocess

from patch_kani import SOURCE_BLOB, TARGET, transform, git

PROPOSAL = "e5998cb6b4294dc57ae6c0f9fa95474832b7c632"
EXPECTED_MODIFIED_BLOB = "0595450771393c20568f541505342c825f58dd98"


def patch(repo: Path) -> None:
    if git(repo, "rev-parse", "HEAD") != PROPOSAL:
        raise ValueError("wrong proposed Kani commit")
    if git(repo, "rev-parse", f"HEAD:{TARGET}") != SOURCE_BLOB:
        raise ValueError("proposed compiler changed the resolver source")
    if git(repo, "status", "--porcelain"):
        raise ValueError("pre-existing working tree changes")
    if git(repo, "hash-object", TARGET) != SOURCE_BLOB:
        raise ValueError("working source differs from proposal")
    original = (repo / TARGET).read_bytes()
    if b"\r" in original:
        raise ValueError("unexpected source newline convention")
    changed = transform(original.decode("utf-8")).encode("utf-8")
    (repo / TARGET).write_bytes(changed)
    if git(repo, "diff", "--name-only") != TARGET:
        raise ValueError("modified unapproved paths")
    subprocess.run(["git", "-C", str(repo), "diff", "--check"], check=True)
    modified = git(repo, "hash-object", TARGET)
    if modified != EXPECTED_MODIFIED_BLOB:
        raise ValueError(f"source transform no longer matches pinned P1: {modified}")
    print(f"PROPOSED_SOURCE\t{PROPOSAL}\t{SOURCE_BLOB}\t{modified}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("repo", type=Path)
    args = cli.parse_args()
    patch(args.repo)
