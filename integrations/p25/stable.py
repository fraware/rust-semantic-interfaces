"""Cross one persistent Kani stub with isolated changes in a local Cargo graph."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

OUT = Path("results").resolve()
ROOT = """pub fn decide() -> u8 { adapter::read() }

#[cfg(kani)]
fn model() -> u8 { 7 }

#[cfg(kani)]
#[kani::proof]
#[kani::stub(adapter::read, model)]
fn modeled() { assert!(decide() == 7, "model mismatch"); }

#[cfg(kani)]
#[kani::proof]
fn deployed() { assert!(decide() == 7, "production drift"); }

#[test]
fn smoke() { assert!(decide() <= 8); }
"""
ADAPTER = """trait Limit { const EXTRA: u8; }
struct Policy;
impl Limit for Policy { const EXTRA: u8 = 0; }

pub fn read() -> u8 {
    leaf::base() + Policy::EXTRA + u8::from(cfg!(alternate))
}
"""
LEAF = "pub fn base() -> u8 { 7 }\n"
events = []


def run(key, label, *argv, flags=""):
    start = time.monotonic()
    env = dict(os.environ,CARGO_TARGET_DIR=str(project/("build-"+key)))
    env.pop("RUSTFLAGS",None)
    if flags:
        env["RUSTFLAGS"] = flags
    p = subprocess.run(argv,cwd=project,env=env,capture_output=True,timeout=300)
    events.append(dict(key=key,label=label,argv=list(argv),flags=flags,rc=p.returncode,seconds=time.monotonic()-start))
    (OUT/"commands.json").write_text(json.dumps(events,indent=2))
    (OUT/key/(label+".out")).write_bytes(p.stdout)
    (OUT/key/(label+".err")).write_bytes(p.stderr)
    print(key,label,p.returncode,flush=True)
    return p


with tempfile.TemporaryDirectory() as tmp:
    project = Path(tmp)
    for name, folder, dependency in (("subject",".","adapter"),("adapter","adapter","leaf"),("leaf","adapter/leaf",None)):
        path = project/folder
        (path/"src").mkdir(parents=True)
        manifest = f'[package]\nname = "{name}"\nversion = "0.1.0"\nedition = "2021"\n'
        if dependency:
            manifest += f'[dependencies]\n{dependency} = {{ path = "{dependency}" }}\n'
        (path/"Cargo.toml").write_text(manifest)
    (project/"src/lib.rs").write_text(ROOT)
    (project/"src/main.rs").write_text('fn main() { println!("{}", subject::decide()); }\n')
    for key in ("base","body","constant","dependency","config","neutral"):
        (OUT/key).mkdir()
        adapter = ADAPTER
        leaf = LEAF
        if key=="body":
            adapter=adapter.replace("leaf::base()", "1 + leaf::base()")
        if key=="constant":
            adapter=adapter.replace("= 0;", "= 1;")
        if key=="dependency":
            leaf=LEAF.replace("7","8")
        if key=="neutral":
            leaf=LEAF.replace("7","3 + 4")
        flags = "--cfg=alternate" if key=="config" else ""
        (project/"adapter/src/lib.rs").write_text(adapter)
        (project/"adapter/leaf/src/lib.rs").write_text(leaf)
        for src in (project/"src/lib.rs",project/"src/main.rs",project/"Cargo.toml",
                    project/"adapter/src/lib.rs",project/"adapter/Cargo.toml",
                    project/"adapter/leaf/src/lib.rs",project/"adapter/leaf/Cargo.toml"):
            if "target" in src.relative_to(project).parts:
                continue
            dst = OUT/key/src.relative_to(project)
            dst.parent.mkdir(exist_ok=True,parents=True)
            dst.write_bytes(src.read_bytes())
        run(key,"native","cargo","run","--offline","--quiet",flags=flags).check_returncode()
        run(key,"test","cargo","test","--offline","--lib",flags=flags).check_returncode()
        (OUT/key/"Cargo.lock").write_bytes((project/"Cargo.lock").read_bytes())
        for part,path in (("subject","."),("adapter","adapter"),("leaf","adapter/leaf")):
            run(key,part,"cargo","rustc","--offline","--manifest-path",path+"/Cargo.toml",
                "--lib","--","--emit=mir="+str(OUT/key/(part+".mir")),flags=flags).check_returncode()
        for harness in ("modeled","deployed"):
            run(key,harness,"cargo","kani","--lib","-Z","stubbing","--harness",harness,
                "--output-format=regular",flags=flags)
