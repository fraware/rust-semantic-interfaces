"""Replay the exact original A2 artifact; do not execute archive members."""
import hashlib
import json
from pathlib import Path
import sys
import zipfile
import check

DIGEST = "f03012f5b6eda3a9bb0d01595b20b07f49435a71fcc447fc5e0f34e3b9275923"
REVISION = "c4a56cfb23cc145b54cb60e51159e57fd7ddefa0"

def main(archive, out):
    check.require(hashlib.sha256(archive.read_bytes()).hexdigest() == DIGEST, "wrong artifact digest")
    out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        check.require(z.testzip() is None, "corrupt archive")
        members = {}
        for member in z.infolist():
            if member.is_dir():
                continue
            name = Path(member.filename).name
            check.require(name not in members, "duplicate basename")
            members[name] = member
        def read(name):
            return z.read(members[name])
        def same(a, b):
            check.require(read(a) == read(b), f"mismatch: {a} / {b}")
        check.require(read("revision.txt").decode().strip() == REVISION, "wrong source revision")
        check.require(b"commit-hash: 137d1d49458b73b7b85d2c1599d8730886d65e47" in read("compiler.txt"), "wrong compiler")
        check.require(read("kani-revision.txt").decode().strip() == "5cc279ed661517b473331148347c7c8c72523c9e", "wrong Kani")
        check.require(read("charon.txt").decode().strip().startswith("01d8875fd599a2a38f56fb96fed6880b8492fb09 "), "wrong Charon")
        check.require(read("cbmc-version.txt").decode().startswith("6.11.0"), "wrong CBMC")
        check.require(not read("stock-wrapper.tsv") and not read("stock-source.patch")
                      and not read("patched-original-source.patch"), "stock/original not clean")
        check.require(bool(read("patched-migrated-source.patch")), "missing migration")
        for arm in check.ARMS:
            same("stock-before.txt", arm + "-stock-after.txt")
            same("stock-Cargo.lock", arm + "-Cargo.lock")
            same("stock-fixture.txt", arm + "-fixture.txt")
            check.require(bool(read(arm + "-sysroot.txt")), "missing sysroot hashes")
            if arm != "stock":
                check.require(b"kani_compiler\t" in read(arm + "-wrapper.tsv"), "missing wrapper evidence")
            for suffix in ("-exit.txt", "-verification.log"):
                name = arm + suffix
                (out / name).write_bytes(read(name))
        (out / "expected.txt").write_bytes(read("expected.txt"))
    check.main(out)
    (out / "replay-provenance.json").write_text(json.dumps({
        "original_run": 50054521933, "artifact": 17118271077, "sha256": DIGEST,
        "original_revision": REVISION, "scope": "archived evidence replay, not fresh execution"
    }, indent=2) + "\n")

if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
