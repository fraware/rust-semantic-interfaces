"""Toggle rustc feature gates on one fixed Kani, CBMC and nightly combination."""
from pathlib import Path
import os
import subprocess
import sys
import time
import json

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from compatkit.modelprobe import instrument

pin = "nightly-2025-01-07"
src = Path(__file__).with_name("case.rs")
out = Path("results").resolve()
events = []
for key, features in [("none",[]), ("div",["unsigned_is_multiple_of"]),
                      ("err",["result_flattening"]), ("both",["unsigned_is_multiple_of","result_flattening"])]:
    folder = out/key
    folder.mkdir()
    flags = ["-Zcrate-attr=feature("+f+")" for f in features]
    env = os.environ.copy()
    if flags:
        env["RUSTFLAGS"] = " ".join(flags)

    def run(label, *cmd):
        start = time.monotonic()
        p = subprocess.run(cmd,env=env,capture_output=True,timeout=240)
        events.append(dict(key=key,label=label,argv=list(map(str,cmd)),flags=flags,rc=p.returncode,
                           seconds=time.monotonic()-start))
        (out/"commands.json").write_text(json.dumps(events,indent=2))
        (folder/(label+".out")).write_bytes(p.stdout)
        (folder/(label+".err")).write_bytes(p.stderr)
        print(key,label,p.returncode,flush=True)
        return p

    run("native","rustc","+"+pin,"--edition=2021",*flags,src,
        "--emit=mir="+str(folder/"case.mir")+",link=case").check_returncode()
    run("table","./case").check_returncode()
    for harness in ("weak","weak_error","strict","strict_error","contract","caller_contract"):
        args = ["-Z","stubbing","-Z","function-contracts","--harness",harness,"--exact","--output-format=regular"]
        run(harness,"kani",src,*args)
        if harness.startswith("weak"):
            body,_,model,_ = instrument(src.read_text(),harness)
            mutated = folder/(model+".rs")
            mutated.write_text(body)
            run("probe_"+harness,"kani",mutated,*args)
