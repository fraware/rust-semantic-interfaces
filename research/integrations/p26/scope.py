"""Independent intervention and production range tests for the Hifitime replay."""
from runner import Trial, OUT, Path, tempfile
from generate import inventory, observe
import re
import sys


with tempfile.TemporaryDirectory() as tmp:
    t = Trial(Path(tmp),"nyx-space/hifitime","f4f9e4a7ae0e4930fc345142be90dff0001c46af")
    mode = sys.argv[1]
    t.checkout(mode,t.parent if mode!="new" else t.fix)
    name = "kani_harness_to_duration_since_j1900"
    path = t.base/"src/epoch/kani_verif.rs"
    data = path.read_bytes()
    spec = inventory(data)[name]
    marker = b"let _ = callee.to_duration_since_j1900();"
    start = data.index(marker,data.index(("fn "+name+"(").encode()))
    from generate import functions
    if mode=="direct":
        data = data[:start]+b"""
        let _ = Epoch::delta_et_tai(0.0);
        let _ = Epoch::inner_g(0.0);
        let _ = callee.leap_seconds(true);
        """+data[start+len(marker):]
    edits = {}
    for _,model in spec["stubs"]:
        for node in functions(data)[model]:
            scope = "local" if node.parent.type=="block" else "module"
            edits[node.child_by_field_name("body").start_byte+1] = (
                f'\n kani::cover!(true, "{scope} {model}");\n'.encode())
    for i,addition in sorted(edits.items(),reverse=True):
        data = data[:i]+addition+data[i:]
    path.write_bytes(data)
    t.call("patch","git","diff","--",path)
    t.call("source","git","grep","-A40","-F","pub fn to_time_scale(&self, ts: TimeScale)","--","src/epoch/mod.rs")
    t.call("scope","prlimit","--as=9500000000","--","cargo","kani","--lib","-Z","function-contracts",
           "-Z","loop-contracts","-Z","stubbing","--harness",name,"--keep-temps",timeout=170)
    t.snapshot("scope")
