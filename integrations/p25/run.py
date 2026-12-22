"""Run every harness independently. Keep failed properties and setup failures distinct."""
import json
from pathlib import Path
import subprocess
import sys
import time

root = Path("results").resolve()
pin = sys.argv[1]
src = Path(__file__).with_name("case.rs")
events = []

def run(label, *cmd):
    start = time.monotonic()
    p = subprocess.run(cmd, capture_output=True, timeout=300)
    events.append(dict(label=label,argv=list(map(str,cmd)),rc=p.returncode,seconds=time.monotonic()-start))
    (root/"commands.json").write_text(json.dumps(events,indent=2))
    (root/(label+".out")).write_bytes(p.stdout)
    (root/(label+".err")).write_bytes(p.stderr)
    print(label,p.returncode,flush=True)
    return p

run("compiler","rustc","+"+pin,"-vV").check_returncode()
run("version","kani","--version")
run("native","rustc","+"+pin,"--edition=2021",src,"--emit=mir="+str(root/"case.mir")+",link=case").check_returncode()
run("table","./case").check_returncode()
for harness in ("weak","reach","strict","fixed","fixed_reach","contract","caller_contract",
                "weak_error","reach_error","strict_error","fixed_error","fixed_reach_error"):
    run(harness,"kani",src,"-Z","stubbing","-Z","function-contracts","--harness",harness,
        "--exact","--output-format=regular")
