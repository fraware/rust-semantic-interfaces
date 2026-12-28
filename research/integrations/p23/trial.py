"""Disposable CI capture. All analyzed programs and dependencies must be trusted."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = Path("results").resolve()
sys.path.insert(0, str(ROOT))
from compatkit.identity import load


class Trial:
    def __init__(self, path, pin):
        self.path = path
        path.mkdir(parents=True)
        self.pin = pin
        self.env = dict(os.environ, RUSTUP_TOOLCHAIN=pin)
        self.records = []

    def run(self, label, *args, check=True, cwd=None, env=None, timeout=600):
        start = time.monotonic()
        p = subprocess.run(args, cwd=cwd or self.path, env=env or self.env, timeout=timeout,
                           capture_output=True)
        dt = time.monotonic()-start
        self.records.append(dict(label=label, argv=list(map(str,args)), rc=p.returncode, seconds=dt))
        (self.path/"commands.json").write_text(json.dumps(self.records, indent=2))
        for kind, body in (("out",p.stdout),("err",p.stderr)):
            (self.path/(label+"."+kind)).write_bytes(body)
        print("P23", label, p.returncode, round(dt,3), flush=True)
        if check and p.returncode:
            print(p.stderr.decode(errors="replace")[-1400:])
            p.check_returncode()
        return p

    def setup(self, consumer=False):
        extras = ["-c","rust-src","-c","rustfmt","-c","clippy"] if consumer else []
        self.run("install","rustup","toolchain","install",self.pin,"--profile","minimal",
                 "-c","rustc-dev","-c","llvm-tools-preview",*extras)
        self.run("identity","rustc","-vV")
        root = self.run("root","rustc","--print","sysroot").stdout.decode().strip()
        self.root = root
        self.env.update(LD_LIBRARY_PATH=root+"/lib", LIBRARY_PATH=root+"/lib")
        flags = ["--cfg","modern"] if consumer else []
        if self.pin == "nightly-2026-12-18":
            flags.extend(["--cfg","december"])
        self.run("adapter","rustc","--edition=2021",HERE/"observer.rs","-L",root+"/lib",
                 *flags,"-o","observe")

    def capture(self, path, methods, *flags, label="capture"):
        path.mkdir(parents=True,exist_ok=True)
        raw = path/"calls.tsv"
        env = dict(self.env, P23_METHODS=methods, P23_OUTPUT=str(raw.resolve()))
        self.run(label,self.path/"observe","--sysroot",self.root,"--edition=2021",
                 "--crate-type=lib","--emit=metadata",*flags,"case.rs",cwd=path,env=env)
        digest, rows = load(path/"case.rs", raw)
        (path/"capture.json").write_text(json.dumps(dict(source=digest, pin=self.pin,
            flags=flags, observations=hashlib.sha256(raw.read_bytes()).hexdigest()),indent=2))
        (path/"libcase.rmeta").unlink(missing_ok=True)
        return rows
