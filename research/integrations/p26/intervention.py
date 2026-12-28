"""Independent intervention and production range tests for the Hifitime replay."""
from runner import Trial, OUT, Path, tempfile
from generate import inventory, observe, functions
import re
import sys


def ranges(spec):
    """Support only the two-scalar-bound grammar and the two signatures in this case."""
    code = ['#[cfg(test)] mod p26 { use super::*; #[test] fn ranges() {',
            'for s in [-4.0e9, -1.0, 0.0, 1.0, 2.3e9, 3.7e9, 4.0e9] {']
    for path, model in spec["stubs"]:
        assumption, = spec["assumptions"][model]
        m = re.fullmatch(r'kani::assume\(((result|delta) >=? -?\d+\.\d+ && \2 <=? \d+\.\d+)\)', assumption)
        if not m:
            raise ValueError(assumption)
        predicate, var = m.groups()
        if path in ("crate::epoch::Epoch::inner_g","crate::epoch::Epoch::delta_et_tai") and var=="result":
            code.append(f'let result = {path}(s); assert!({predicate});')
        elif path=="crate::epoch::Epoch::leap_seconds" and var=="delta":
            code.append('for flag in [false,true] { let e = Epoch::from_tai_seconds(s);')
            code.append(f'let leap = {path}(&e,flag); println!("leap {{:?}}",leap);')
            code.append('if let Some(delta) = leap { assert!('+predicate+'); } }')
        else:
            raise ValueError(path)
    return "\n".join(code+['} } }'])


with tempfile.TemporaryDirectory() as tmp:
    t = Trial(Path(tmp),"nyx-space/hifitime","f4f9e4a7ae0e4930fc345142be90dff0001c46af")
    mode = sys.argv[1]
    t.checkout(mode,t.parent if mode=="old" else t.fix)
    name = "kani_harness_to_duration_since_j1900"
    path = t.base/"src/epoch/kani_verif.rs"
    data = path.read_bytes()
    spec = inventory(data)[name]
    # A range test is common to all candidates only when every bound agrees.
    for _,model in spec["stubs"]:
        expressions = {tuple(re.findall(r"kani::assume\([^;]+\)",n.text.decode()))
                       for n in functions(data)[model]}
        bounds, = expressions
        spec["assumptions"][model] = list(bounds)
    # Fail on model entry, before any model-specific assumptions.
    patch = observe(data,name).replace(b'kani::cover!(true, "P26 stub_',b'kani::assert(false, "P26 stub_')
    path.write_bytes(patch)
    t.call("patch","git","diff","--",path)
    t.call("trap","prlimit","--as=9500000000","--","cargo","kani","--lib","-Z","function-contracts",
           "-Z","loop-contracts","-Z","stubbing","--harness",name,"--keep-temps",timeout=150)
    t.snapshot("trap")
    path.write_bytes(data)
    lib = t.base/"src/epoch/mod.rs"
    lib.write_text(lib.read_text()+"\n"+ranges(spec)+"\n")
    t.call("obligations","git","diff","--",lib)
    t.call("production","cargo","test","--lib","p26::ranges","--","--nocapture",timeout=300)
