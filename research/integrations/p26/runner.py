"""Run trusted upstream code only on disposable runners without write credentials."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import tempfile
import time

OUT = Path("results").resolve()


class Trial:
    def __init__(self, base, repo, commit, *, single=False):
        self.base = base
        self.events = []
        self.call("init","git","init",check=True)
        self.call("fetch","git","fetch","--depth=2","https://github.com/"+repo+".git",commit,check=True)
        self.parent = self.call("parent","git","rev-parse",commit+"^",check=True).strip()
        self.fix = commit
        self.call("diff","git","diff",self.parent,self.fix,check=True)
        self.checkout("origin",commit if single else self.parent)
        self.call("fetch_deps","cargo","fetch",check=True,timeout=420)
        self.lock = (self.base/"Cargo.lock").read_bytes()
        (OUT/"Cargo.lock").write_bytes(self.lock)

    def checkout(self, tag, rev):
        self.call(tag+"-checkout","git","checkout","--detach","--force",rev,check=True)
        if self.call(tag+"-head","git","rev-parse","HEAD",check=True).strip()!=rev:
            raise ValueError("revision drift")
        if hasattr(self,"lock") and (self.base/"Cargo.lock").read_bytes()!=self.lock:
            raise ValueError("upstream lock change")

    def call(self, tag, *argv, check=False, timeout=180):
        start = time.monotonic()
        try:
            p = subprocess.run(["timeout","-k","8",str(timeout),*argv],cwd=self.base,
                               capture_output=True,timeout=timeout+20)
        except subprocess.TimeoutExpired as e:
            p = subprocess.CompletedProcess(argv,124,e.stdout or b"",e.stderr or b"")
        self.events.append(dict(label=tag,argv=list(map(str,argv)),seconds=time.monotonic()-start,rc=p.returncode))
        for suffix,raw in (("out",p.stdout),("err",p.stderr)):
            (OUT/(tag+"."+suffix)).write_bytes(raw)
        (OUT/"commands.json").write_text(json.dumps(self.events,indent=2))
        print(tag,p.returncode,round(self.events[-1]["seconds"],3),flush=True)
        if check:
            p.check_returncode()
        return p.stdout.decode(errors="replace")

    def snapshot(self, tag):
        files = list((self.base/"target").rglob("*kani-metadata.json"))
        for i,path in enumerate(files):
            (OUT/f"{tag}-{i}.json").write_bytes(path.read_bytes())
        paths = [str(p.relative_to(self.base)) for p in (self.base/"target").rglob("*")
                 if p.suffix in (".goto",".symtab",".out") or "kani-metadata" in p.name]
        (OUT/(tag+".files")).write_text("\n".join(paths))
        if (self.base/"Cargo.lock").read_bytes()!=self.lock:
            raise ValueError("lock drift")
