"""Causal exposure test for the *actual* two modified Kani trait lookup helpers.

This module reads the pinned Kani source and exact P1 migration. It introduces
trace-only and fault-injection variants; no permanent Rust API changes or
upstream writes. All transformations reject source drift.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import subprocess

from patch_kani import SOURCE_BLOB, TARGET, UPSTREAM, git, transform

P1_BLOB = "0595450771393c20568f541505342c825f58dd98"

STABLE_ENTRY = '''    debug!(?name, ?trait_def, "resolve_in_trait_def_stable");'''
LEGACY_ENTRY = '''    debug!(?name, ?trait_id, "resolve_in_trait_def");'''

# Each probe prints relevant *runtime* calls, not merely source presence.
# Prefix is unique to this experiment and unsuitable for production.
PROBE_STABLE = '''    if matches!(name, "foo" | "bar" | "generic_fn" | "base_method" | "derived_method" | "compute" | "default_compute") {
        eprintln!("P5_CALL\\\\tstable\\\\t{name}");
    }'''
PROBE_LEGACY = '''    if matches!(name, "foo" | "bar" | "generic_fn" | "base_method" | "derived_method" | "compute" | "default_compute") {
        eprintln!("P5_CALL\\\\tlegacy\\\\t{name}");
    }'''
FAULT_STABLE = '''    if name == "bar" {
        panic!("P5_POISON_STABLE_BAR");
    }'''
FAULT_LEGACY = '''    if name == "bar" {
        panic!("P5_POISON_LEGACY_BAR");
    }'''


def variant(original: str, mode: str) -> str:
    """Derive independently checked patch variants from exactly P1 output."""
    if mode not in {"probe", "fault_stable", "fault_legacy"}:
        raise ValueError(f"unknown mode: {mode}")
    if original.count(STABLE_ENTRY) != 1 or original.count(LEGACY_ENTRY) != 1:
        raise ValueError("lookup function anchor drift or duplicate")
    patched = transform(original)
    if mode == "probe":
        stable, legacy = PROBE_STABLE, PROBE_LEGACY
    elif mode == "fault_stable":
        stable, legacy = FAULT_STABLE, ""
    else:
        stable, legacy = "", FAULT_LEGACY
    # The insertion occurs inside each function, immediately after its tracing call.
    if stable:
        patched = patched.replace(STABLE_ENTRY, STABLE_ENTRY + "\n" + stable, 1)
    if legacy:
        patched = patched.replace(LEGACY_ENTRY, LEGACY_ENTRY + "\n" + legacy, 1)
    if patched == transform(original):
        raise ValueError("missing probe or injection")
    return patched


def apply(repo: Path, mode: str) -> None:
    if git(repo, "rev-parse", "HEAD") != UPSTREAM:
        raise ValueError("wrong Kani Git commit")
    if git(repo, "rev-parse", f"HEAD:{TARGET}") != SOURCE_BLOB:
        raise ValueError("pinned original source changed")
    path = repo / TARGET
    if path.read_bytes().decode("utf-8").count(STABLE_ENTRY) != 1:
        raise ValueError("missing stable function anchor")
    # A preceding experimental variant is permitted only in this exact file.
    # Every new arm is rebuilt from the authoritative original Git blob.
    dirty = git(repo, "diff", "--name-only")
    if dirty not in ("", TARGET):
        raise ValueError("unexpected dirty Kani paths")
    # Always derive from the pinned original blob, not a possibly contaminated
    # preceding instrumentation variant.
    baseline = subprocess.check_output(
        ["git", "-C", str(repo), "show", f"HEAD:{TARGET}"]
    )
    if b"\r" in baseline:
        raise ValueError("unexpected source newlines")
    output = variant(baseline.decode("utf-8"), mode).encode("utf-8")
    path.write_bytes(output)
    if git(repo, "diff", "--name-only") != TARGET:
        raise ValueError("changed unapproved source files")
    subprocess.run(["git", "-C", str(repo), "diff", "--check"], check=True)
    print(f"P5_VARIANT\t{mode}\t{git(repo, 'hash-object', TARGET)}", flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("repo", type=Path)
    cli.add_argument("mode", choices=("probe", "fault_stable", "fault_legacy"))
    args = cli.parse_args()
    apply(args.repo, args.mode)
