"""Direct Kani coverage and contract-precondition sensitivity on unchanged caller text."""
from pathlib import Path
import json
import subprocess
import time
import sys

out = Path("results").resolve()
src = Path(__file__).with_name("case.rs").read_text()
src += """
#[cfg(kani)]
#[kani::proof]
#[kani::stub_verified(policy)]
fn broad_contract() {
    let n: u8 = kani::any();
    assert!(!dispatch(n) || n == 0);
}
#[cfg(kani)]
#[kani::proof]
#[kani::stub_verified(policy)]
fn qualified_contract() {
    let n: u8 = kani::any();
    assert!(!repaired(n) || n == 0);
}
"""
events = []
for key in ("normal","restricted","coverage"):
    folder = out/key
    folder.mkdir()
    text = src
    if key=="restricted":
        text = text.replace("requires(d == 0)","requires(d == 0 && n != 0)")
    if key=="coverage":
        text = text.replace("-> bool { false }",'-> bool { kani::cover!(true, "P25 divisor reached"); false }')
        text = text.replace("-> Result<u8,u8> { Err(1) }",
                            '-> Result<u8,u8> { kani::cover!(true, "P25 error reached"); Err(1) }')
    case = folder/"case.rs"
    case.write_text(text)
    names = ("weak","weak_error") if key=="coverage" else ("contract","broad_contract","qualified_contract")
    for name in names:
        cmd = ["kani",str(case),"-Z","stubbing","-Z","function-contracts","--harness",name,
               "--exact","--output-format=regular"]
        start = time.monotonic()
        p = subprocess.run(cmd,capture_output=True,timeout=240)
        events.append(dict(key=key,label=name,rc=p.returncode,seconds=time.monotonic()-start,argv=cmd))
        (out/"commands.json").write_text(json.dumps(events,indent=2))
        (folder/(name+".out")).write_bytes(p.stdout)
        (folder/(name+".err")).write_bytes(p.stderr)
        print(key,name,p.returncode,flush=True)
