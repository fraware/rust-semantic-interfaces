"""Historic, deliberate narrowing of Hifitime time scale selection."""
from runner import Trial, OUT, Path, tempfile
from generate import inventory, observe
import json
import sys

name = "kani_harness_to_duration_since_j1900"
with tempfile.TemporaryDirectory() as tmp:
    t = Trial(Path(tmp),"nyx-space/hifitime","f4f9e4a7ae0e4930fc345142be90dff0001c46af")
    mode = sys.argv[1]
    t.checkout(mode,t.parent if mode=="old" else t.fix)
    path = t.base/"src/epoch/kani_verif.rs"
    data = path.read_bytes()
    spec = inventory(data)[name]
    (OUT/"spec.json").write_text(json.dumps(spec,indent=2))
    args = ["prlimit","--as=9500000000","--","cargo","kani","--lib","-Z","function-contracts",
            "-Z","loop-contracts","-Z","stubbing","--harness",name,"--keep-temps"]
    t.call("definitions","git","grep","-A14","-E","fn (to_duration_since_j1900|inner_g|delta_et_tai|leap_seconds)\\(","--","src/epoch")
    for tag in ("original","observed","contract","removed"):
        path.write_bytes(data)
        if tag=="observed":
            path.write_bytes(observe(data,name))
        if tag=="removed":
            pos = data.index(("fn "+name+"(").encode())
            start = data.rindex(b"#[kani::proof]",0,pos)
            path.write_bytes(data[:start]+b"#[kani::proof]\n    "+data[pos:])
        t.call(tag+"-patch","git","diff","--",path)
        if tag=="contract":
            args[args.index(name)] = "kani_harness_Epoch_from_duration"
        elif tag=="removed":
            args[args.index("kani_harness_Epoch_from_duration")] = name
        t.call(tag,*args,timeout=160)
        t.snapshot(tag)
