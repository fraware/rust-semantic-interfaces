"""Replay the private source edits in either order. No compiler is executed.

Supply directories named for the four full commits within SNAPSHOTS. Each
directory holds the upstream files listed in transfer_5344_inputs.json.
Only the pinned local migration script is executed, in temporary Git fixtures.
"""
import argparse
import difflib
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "evolution"
TARGET = "kani-compiler/src/kani_middle/codegen_units.rs"
PROVIDER = ("compiler/rustc_public/src/crate_def.rs", "compiler/rustc_public/src/compiler_interface.rs")
KANI = ("9bf41c80c4f6aa222b437f0bcf80d15c632b2867", "e5998cb6b4294dc57ae6c0f9fa95474832b7c632")
RUST = ("137d1d49458b73b7b85d2c1599d8730886d65e47", "78147363537551730187a46a130ed2bc2b08a8bd")


def blob(data: bytes) -> str:
    """Compute a Git SHA-1 blob identity on original bytes."""
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def read_inputs(root: Path) -> dict[str, bytes]:
    """Fail closed on changed files, including the two private inputs."""
    inputs = {}
    manifest = json.loads((HERE / "transfer_5344_inputs.json").read_text(encoding="utf-8"))
    for name, expected in manifest.items():
        path = (ROOT if name.startswith(("integration/", "review/")) else root) / name
        data = path.read_bytes()
        if blob(data) != expected:
            raise ValueError(f"Git blob mismatch for {name}")
        inputs[name] = data
    return inputs


def run(root, *args, data=b"", check=True):
    env = {"PATH": os.environ["PATH"], "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_CONFIG_GLOBAL": os.devnull, "HOME": str(root)}
    proc = subprocess.run(args, cwd=root, env=env, input=data, capture_output=True)
    if check and proc.returncode:
        raise RuntimeError(f"{args} failed: {proc.stderr.decode(errors='replace')}")
    return proc


def setup(root, files):
    root.mkdir()
    run(root, "git", "init", "-q", "--template=", "--object-format=sha1")
    for path, data in files.items():
        (root / path).parent.mkdir(exist_ok=True, parents=True)
        (root / path).write_bytes(data)
    run(root, "git", "add", ".")
    run(root, "git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
        "commit", "-qm", "Exact source fixture")


def patch(before: bytes, after: bytes) -> bytes:
    """Render three lines of context around each changed region."""
    return b"".join(difflib.diff_bytes(
        difflib.unified_diff, before.splitlines(True), after.splitlines(True),
        b"a/" + TARGET.encode(), b"b/" + TARGET.encode(), n=3))


def apply(root, edit):
    run(root, "git", "apply", "--check", "-", data=edit)
    run(root, "git", "apply", "-", data=edit)


def verify_edits(old, new, migrated, result):
    """Check all four independently specified upstream edits, including order."""
    changes = [
        (b"rustc_session::config::OutputType", b"rustc_session::output::OutputType"),
        (b"= *const_op.const_.ty().kind()", b"= const_op.const_.ty().kind()"),
        (b"match *ty.kind() {", b"match ty.kind() {"),
        (b"=> Some(*inner),", b"=> Some(inner),"),
    ]
    for before, after in ((old, new), (migrated, result)):
        for left, right in changes:
            if before.count(left) != 1:
                raise ValueError(f"missing or ambiguous edit: {left}")
            before = before.replace(left, right)
        if before != after:
            raise ValueError("unaccounted upstream difference")
    if result.count(b"owner.required_consts()") != 1 or b"body.required_consts()" in result:
        raise ValueError("unexpected extraction")
    if patch(old, migrated) != patch(new, result):
        raise ValueError("migration diff drift")


def replay(root: Path) -> dict:
    src = read_inputs(root)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        # Empty appendix isolates the production edit from private test additions.
        script = work / "migrate.py"
        script.write_bytes(src["integration/migrate.py"])
        appendix = work / "empty"
        appendix.touch()
        old, new = (src[f"{ref}/{TARGET}"] for ref in KANI)
        a, b = work / "base", work / "proposed"
        setup(a, {TARGET: old})
        setup(b, {TARGET: new})
        for directory in (a, b):
            proc = run(directory, sys.executable, "-I", script, directory, "migrated",
                       appendix, check=False)
            if directory == b:
                if (proc.returncode != 1 or proc.stderr.strip() != b"Kani source mismatch"
                        or (b / TARGET).read_bytes() != new):
                    raise ValueError("historical version guard failed")
            elif proc.returncode:
                raise RuntimeError(proc.stderr.decode(errors="replace"))
        migrated = (a / TARGET).read_bytes()
        apply(a, patch(old, new))
        apply(b, patch(old, migrated))
        result = (b / TARGET).read_bytes()
        if result != (a / TARGET).read_bytes():
            raise ValueError("order changed output")
        verify_edits(old, new, migrated, result)
        # Cross-check the two contextual patches with a three-way merge.
        baseline, upgraded, adapted = (work / f for f in ("old", "new", "migrated"))
        for path, content in ((baseline, old), (upgraded, new), (adapted, migrated)):
            path.write_bytes(content)
        for left, right in ((upgraded, adapted), (adapted, upgraded)):
            merged = run(work, "git", "merge-file", "-p", left, baseline, right)
            if merged.stdout != result:
                raise ValueError("three-way merge disagrees with contextual patches")
        providers = {}
        for ref in RUST:
            dst = work / ref
            setup(dst, {p: src[f"{ref}/{p}"] for p in PROVIDER})
            apply(dst, src["review/candidate.patch"])
            providers[ref] = {p: blob((dst / p).read_bytes()) for p in PROVIDER}
        if providers[RUST[0]] != providers[RUST[1]]:
            raise ValueError("patched provider source mismatch")
        return {"scope": "retrospective text replay only", "kani_base": KANI[0],
                "kani_proposed": KANI[1], "migration_base_blob": blob(migrated),
                "migration_proposed_blob_both_orders": blob(result),
                "migration_patch_sha256": hashlib.sha256(patch(old, migrated)).hexdigest(),
                "original_script_rejected_proposed_blob": True,
                "upstream_replacements_retained": 4, "patched_provider_blobs": providers,
                "builds": 0, "maintenance_time": None}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("snapshots", type=Path)
    print(json.dumps(replay(cli.parse_args().snapshots), indent=2, sort_keys=True))
