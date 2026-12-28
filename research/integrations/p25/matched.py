"""Cross two rustc builds and two edits with the same archived project lock."""
from pathlib import Path
import tempfile
import json
import subprocess
import time
import zipfile

out = Path("results").resolve()
out.mkdir()
pins = ["nightly-2025-08-06","nightly-2026-11-23"]
events = []


def run(label,*cmd,check=True):
    start = time.monotonic()
    p = subprocess.run(cmd,cwd=project,capture_output=True,timeout=600)
    events.append(dict(label=label,argv=list(map(str,cmd)),rc=p.returncode,seconds=time.monotonic()-start))
    (out/"commands.json").write_text(json.dumps(events,indent=2))
    (out/(label+".out")).write_bytes(p.stdout)
    (out/(label+".err")).write_bytes(p.stderr)
    print(label,p.returncode,flush=True)
    if check:
        p.check_returncode()


with tempfile.TemporaryDirectory() as work:
    project = Path(work)
    with zipfile.ZipFile("evidence/p25/legacy-redis.zip") as original:
        (project/"Cargo.lock").write_bytes(original.read("Cargo.lock"))
    fix = "219296f65bcc02fc650bd3346c2ea70614fc6b39"
    run("init","git","init")
    run("fetch","git","fetch","--depth=2","https://github.com/payjoin/rust-payjoin.git",fix)
    run("checkout","git","checkout","--detach",fix+"^")
    run("update","cargo","+"+pins[1],"update","-p","redis","--precise","0.23.5")
    lock = (project/"Cargo.lock").read_bytes()
    (out/"Cargo.lock").write_bytes(lock)
    for pin in pins:
        run(pin+"-version","rustc","+"+pin,"-vV")
        run(pin+"-deps","cargo","+"+pin,"fetch","--locked")
        for stage,sha in (("parent",fix+"^"),("repair",fix)):
            key = pin+"-"+stage
            run(key+"-checkout","git","checkout","--detach",sha)
            run(key+"-head","git","rev-parse","HEAD")
            run(key,"cargo","+"+pin,"check","--manifest-path","payjoin-directory/Cargo.toml",
                "--lib","--frozen","--message-format=json",check=False)
            if (project/"Cargo.lock").read_bytes()!=lock:
                raise ValueError("lock drift")
