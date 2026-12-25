"""Run prior, uncut coverage and unconditional shadow in separate directories."""
import json
import os
from pathlib import Path
import platform
import shutil
import sys
import tempfile
import time
from bind import bind, standalone, sha, identity
from gate import decision
from history import OUT, call, EVENTS


def controls():
    old = Path(__file__).with_name("control.rs").read_bytes()
    new = old.replace(b"{ 2 }",b"{ 9 }").replace(b"{ 3 }",b"{ 8 }")
    path = "control.rs"
    facts, probe = bind({path:old},{path:new})
    return facts, dict(old=old,new=new,probe=probe[path])


def context(root):
    version = call(root,"verifier","kani","--version")
    compiler = call(root,"compiler","rustc","-vV")
    home = Path.home()/".kani"/"kani-0.68.0"
    tools = [Path(shutil.which("kani"))]
    for name in ("kani-compiler","cbmc","kani-driver","goto-instrument","goto-cc"):
        tools.extend(p for p in home.rglob(name) if p.is_file())
    return dict(verifier=version,compiler=compiler,platform=platform.platform(),
                binaries={str(p):sha(p.read_bytes()) for p in tools},
                environment={k:os.environ.get(k) for k in
                             ("RUSTFLAGS","RUSTUP_TOOLCHAIN","KANI_FLAGS","CARGO_BUILD_TARGET")})


def execute(root, facts, versions, config, selected, limit=180, flags=()):
    rows = {}
    for i, harness in enumerate(selected):
        if harness not in facts["harnesses"]:
            raise ValueError("unbound proof "+harness)
        args = ["kani","subject.rs","--harness",harness,*flags]
        ctx = identity([config,args])
        records = {}
        row = dict(args=args,context=ctx,runs={})
        for phase in ("old","probe","new"):
            work = root/(str(i)+"-"+phase)
            work.mkdir()
            tag = work.name
            data = versions[phase]
            if list(facts[phase].values()) != [sha(data)]:
                raise ValueError("input drift")
            (work/"subject.rs").write_bytes(data)
            call(work,tag,*args,limit=limit,required=False)
            raw = (OUT/(tag+".out")).read_bytes()
            info = dict(sha=sha(raw),rc=EVENTS[-1]["rc"],sources=facts[phase],context=ctx,tag=tag)
            records[phase] = dict(info,raw=raw)
            row["runs"][phase] = info
            if phase == "old":
                row["pin"] = sha(raw)
            if phase == "probe":
                start = time.monotonic()
                row["decision"] = decision(facts,harness,records,ctx,row["pin"])
                row["scoring"] = time.monotonic()-start
        rows[harness] = row
        (OUT/"report.json").write_text(json.dumps(dict(binding=facts,config=config,rows=rows),indent=2))


def main(root, args):
    config = context(root)
    if args:
        repo,revision,*selected = args
        source = root/"repo"
        source.mkdir()
        call(source,"init","git","init","-q")
        call(source,"fetch","git","fetch","--no-tags","--depth=2",
             "https://github.com/"+repo+".git",revision,limit=240)
    start = time.monotonic()
    facts, data = standalone(source,revision) if args else controls()
    facts["binding_seconds"] = time.monotonic()-start
    execute(root,facts,data,config,(selected if args else []) or list(facts["harnesses"]))


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        main(Path(tmp),sys.argv[1:])
