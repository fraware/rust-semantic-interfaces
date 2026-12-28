"""Disposable upstream worktrees only. Preserve every command, including failures."""
import json
import re
import sys
import tempfile
from pathlib import Path
from runner import Trial, OUT
from infer import instrument

DB = ("Logical-Works-Inc/logical-DB","2bb4dc4564ff7aed7393ca7dbb4c3333513aca85")
EDM = ("pranavo72bex/Easy-Download-Manager","3d5299e4dc27624ee61ffd5989c137f744410b00")


def run(t, project, era, bounded):
    t.checkout(era, t.parent if era=="old" else t.fix)
    db = project=="db"
    src = t.base/("kernel/src/verify.rs" if db else "crates/edm-core/src/quota.rs")
    impl = t.base/"kernel/src/model.rs" if db else src
    package = "logical-db" if db else "edm-core"
    name = "decode_is_total_and_reencode_reproduces_the_input" if db else (
        "verify_meter_spent" if era=="old" else "verify_meter_roll")
    args = ["cargo","kani","-p",package,"--lib","--output-format=regular"]
    if not db:
        args += ["-Z","function-contracts","--default-unwind","3"]
    if bounded:
        args = ["prlimit","--as=8500000000","--",*args]
    limit = 165 if bounded else 140
    data = src.read_bytes()
    production = impl.read_bytes()
    t.call("original",*args,"--harness",name,timeout=limit)
    t.snapshot("original")
    src.write_bytes(instrument(data,name))
    if not db:
        src.write_bytes(instrument(src.read_bytes(),"roll"))
    t.call("patch","git","diff","--",src,check=True)
    t.call("observed",*args,"--harness",name,timeout=limit)
    src.write_bytes(data)
    if bounded and not db:
        needle = b"if over {"
        if data.count(needle)!=1:
            raise ValueError("roll branch ambiguous")
        src.write_bytes(data.replace(needle, needle+b'\n eprintln!("P27 period reset");'))
        t.call("roll-native","cargo","test","--lib","-p",package,
               "the_allowance_is_spent_and_comes_back_after_its_period","--","--nocapture",timeout=300)
        src.write_bytes(data)
    if db:
        impl.write_bytes(production+Path(__file__).with_name("boundary.rs").read_bytes())
        log = t.call("native","cargo","test","--lib","-p",package,"p27_roundtrip","--","--nocapture",timeout=300)
        impl.write_bytes(production)
        matches = re.findall(r"P27 mismatch (\[[\d, ]+\]) consumed",log)
        if matches:
            buf = json.loads(matches[-1])
            assert all(type(b)==int and 0<=b<=255 for b in buf)
            probe = """
#[kani::proof]
#[kani::unwind(32)]
fn p27_replay() {
    let input: &[u8] = &"""+str(buf)+""";
    let mut cursor = input;
    if let Ok(row) = decode_row(&mut cursor) {
        let mut out = Vec::new();
        encode_row(&row,&mut out).unwrap();
        assert!(input[..input.len()-cursor.len()] == out, "P27 accepted prefix mismatch");
    }
}
"""
            src.write_bytes(data+probe.encode())
            t.call("witness","git","diff","--",src,check=True)
            t.call("counterexample",*args,"--harness","p27_replay")
            src.write_bytes(data)
    t.call("clean","git","diff","--exit-code","--",src,impl,check=True)
    t.call("suite","cargo","test","--lib","-p",package,*([] if db else ["quota::"]),timeout=240)
    t.snapshot("final")


def main(bounded=False):
    project,era = sys.argv[1].split("-")
    with tempfile.TemporaryDirectory() as tmp:
        run(Trial(Path(tmp),*(DB if project=="db" else EDM)),project,era,bounded)


if __name__=="__main__":
    main()
