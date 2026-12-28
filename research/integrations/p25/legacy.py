"""Cross actual upstream edits with Rust editions. No external service credentials."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

CASES = {
    "snow": ("estie-inc/snowflake-connector-rs", "1b483eeb5ce93ff7fcc45f89460b9f664603adec", "."),
    "redis": ("payjoin/rust-payjoin", "219296f65bcc02fc650bd3346c2ea70614fc6b39", "payjoin-directory"),
}
import os
os.environ["CARGO_RESOLVER_INCOMPATIBLE_RUST_VERSIONS"]="fallback"
out = Path("results").resolve()
out.mkdir()
repo, fix, member = CASES[sys.argv[1]]
events = []

def run(label, *cmd, check=True):
    start = time.monotonic()
    p = subprocess.run(cmd,cwd=base,capture_output=True,timeout=700)
    events.append(dict(label=label,argv=list(map(str,cmd)),rc=p.returncode,seconds=time.monotonic()-start))
    (out/"commands.json").write_text(json.dumps(events,indent=2))
    (out/(label+".out")).write_bytes(p.stdout)
    (out/(label+".err")).write_bytes(p.stderr)
    print(label,p.returncode,flush=True)
    if check:
        p.check_returncode()
    return p.stdout.decode().strip()

with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    run("version","rustc","-vV")
    run("init","git","init")
    run("fetch","git","fetch","--depth=2","https://github.com/"+repo+".git",fix)
    parent = run("parent","git","rev-parse",fix+"^")
    run("diff","git","diff",parent,fix)
    run("checkout","git","checkout","--detach",parent)
    manifest = base/member/"Cargo.toml"
    run("resolve","cargo","fetch","--manifest-path",manifest)
    lock = (base/"Cargo.lock").read_bytes()
    (out/"Cargo.lock").write_bytes(lock)
    for stage,sha in (("parent",parent),("repair",fix)):
        run(stage+"-checkout","git","checkout","--detach","--force",sha)
        if run(stage+"-head","git","rev-parse","HEAD")!=sha:
            raise ValueError("unexpected HEAD")
        original = manifest.read_text()
        for edition in ("2021","2024"):
            key = stage+"-"+edition
            body,n = re.subn(r'(?m)^edition = "20\d\d"$','edition = "'+edition+'"',original)
            if n!=1:
                raise ValueError("manifest edition")
            manifest.write_text(body)
            run(key+"-edit","git","diff","--",manifest)
            args = ["--manifest-path",manifest,"--lib","--frozen"]
            run(key+"-test","cargo","test",*args,"--","--test-threads=1",check=False)
            run(key+"-mir","cargo","rustc",*args,"--message-format=json","--",
                "--emit=mir="+str(out/(key+".mir")),"-Wtail-expr-drop-order",
                "-Wdependency-on-unit-never-type-fallback","-Cmetadata="+key,check=False)
            if stage=="parent" and edition=="2021":
                run("newer","cargo","+nightly-2026-11-23","check",*args,"--message-format=json",check=False)
            if (base/"Cargo.lock").read_bytes()!=lock:
                raise ValueError("lock drift")
