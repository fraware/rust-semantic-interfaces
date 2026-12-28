"""Post-discovery runtime validation on disposable instrumented copies only."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
import tomllib
from control import Run, PINS, OUT
from replay import REPOS

SITES = {
    "dotslash": ("src/util/file_lock.rs","c72cc688a5c66d25e542fddf050710581768af65"),
    "hld": ("src/hld.rs","01af367ecdfb1f68190e73b302cc7779444c8725"),
}


def marker(path):
    # A fixed absolute path also works for tests which clear their environment.
    return ('{ use std::io::Write as _; let mut f = std::fs::OpenOptions::new()'
            '.create(true).append(true).open('+json.dumps(str(path))+').unwrap();'
            ' f.write_all(b"x").unwrap(); }')


def trace(base, name, pin):
    origin, fix = REPOS[name]
    source, parent = SITES[name]
    t = Run(base,pin)
    t.run("install","rustup","toolchain","install",pin,"--profile","minimal")
    t.run("version","rustc","-vV")
    t.run("init","git","init")
    t.run("fetch","git","fetch","--depth=2","https://github.com/"+origin+".git",fix)
    t.run("checkout","git","checkout","--detach",parent)
    t.run("deps","cargo","fetch","--locked")
    home = Path(t.env.get("CARGO_HOME",Path.home()/".cargo"))
    original, = list((home/"registry/src").glob("*/fs2-0.4.3"))
    archive = home/"registry/cache"/original.parent.name/"fs2-0.4.3.crate"
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    if digest != "9564fc758e15025b46aa6643b1b77d047d1a56a1aea6e01002ac0c7026876213":
        raise ValueError("unexpected dependency")
    patch = base/"patched"
    shutil.copytree(original,patch)
    lib = patch/"src/lib.rs"
    body, hits = re.subn(r"fn unlock\(&self\)[^{;]*\{",
                         lambda m:m.group()+marker(base/"provider.trace"),lib.read_text())
    if hits != 1:
        raise ValueError("dependency anchor mismatch")
    lib.write_text(body)
    t.run("instrument","git","diff","--no-index",original/"src/lib.rs",lib,check=False)
    for tag, sha in (("parent",parent), ("repair",fix)):
        t.run(tag+"-checkout","git","checkout","--detach","--force",sha)
        path = base/source
        lines = path.read_text().splitlines(keepends=True)
        index, = [i for i,line in enumerate(lines) if ".unlock()" in line or "FileExt::unlock(" in line]
        lines.insert(index, marker(base/"site.trace")+"\n")
        path.write_text("".join(lines))
        t.run(tag+"-edit","git","diff","--",source)
        lock = base/"Cargo.lock"
        (t.out/(tag+".lock")).write_bytes(lock.read_bytes())
        for label in ("site","provider"):
            (base/(label+".trace")).unlink(missing_ok=True)
        t.run(tag+"-test","cargo","test","--offline","--no-fail-fast","--config",
              "patch.crates-io.fs2.path="+json.dumps(str(patch)),"--","--test-threads=1",check=False)
        (t.out/(tag+"-patched.lock")).write_bytes(lock.read_bytes())
        counts = {}
        for label in ("site","provider"):
            tracefile = base/(label+".trace")
            raw = tracefile.read_bytes() if tracefile.exists() else b""
            counts[label] = len(raw)
            (t.out/(tag+"-"+label+".txt")).write_text(raw.decode()+"\n")
        print(tag, counts)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        name, date = sys.argv[1].split("_")
        trace(Path(tmp),name,"nightly-2025-"+date)
