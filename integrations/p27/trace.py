"""Trace the introducing change and test a local strict-decoding candidate."""
import json
import re
import sys
import tempfile
from pathlib import Path
from runner import Trial, OUT
from replay import DB

INTRO = (DB[0],"bd080033e258f935628d4380bb5803de00533ab2")


def run(t, mode):
    prior = mode=="prior"
    t.checkout(mode,t.parent if prior else t.fix)
    model = t.base/"kernel/src/model.rs"
    verify = t.base/"kernel/src/verify.rs"
    package = "logical-db" if mode=="candidate" else "ldb-kernel"
    base = model.read_text()
    suite = ["cargo","test","--lib","-p",package]
    test = Path(__file__).with_name("boundary.rs").read_text()
    test = test.replace("[Op::Put(vec![]),Op::Put(vec![0]),Op::Delete]", "[Op::Put(vec![]),Op::Put(vec![0])]")
    if prior:
        test = test.replace("[Op::Put(vec![]),Op::Put(vec![0])]","[vec![],vec![0]]")
        test = test.replace("ts:0, op }","ts:0, payload:op }")
    model.write_text(base+test)
    t.call("adapter","git","diff","--",model)
    log = t.call("native",*suite,"p27_roundtrip","--","--nocapture",timeout=300)
    model.write_text(base)
    if mode!="candidate":
        t.call("suite",*suite)
        return
    matches = re.findall(r"P27 mismatch (\[[\d, ]+\]) consumed",log)
    if not matches:
        raise ValueError("no native discrepancy for expansion")
    witness = json.loads(matches[-1])
    assert all(type(b)==int and 0<=b<=255 for b in witness)
    # Explore the entire final-byte class, including zero and nonzero.
    proof = """
#[kani::proof]
#[kani::unwind(32)]
fn p27_family() {
    let mut buf: [u8; SIZE] = SEED;
    buf[SIZE-1] = kani::any();
    let mut cursor = &buf[..];
    if let Ok(row) = decode_row(&mut cursor) {
        let mut out = Vec::new();
        encode_row(&row,&mut out).unwrap();
        assert!(buf[..buf.len()-cursor.len()] == out, "P27 family mismatch");
    } else {
        kani::cover!(true, "P27 rejected");
    }
}
""".replace("SIZE",str(len(witness))).replace("SEED",str(witness))
    original = verify.read_text()
    verify.write_text(original+proof)
    args = ["cargo","kani","-p",package,"--lib","--harness"]
    t.call("family",*args,"p27_family")
    needle = "2 => Op::Delete,"
    if base.count(needle)!=1:
        raise ValueError("ambiguous decoder")
    fixed = base.replace(needle,"2 if payload.is_empty() => Op::Delete,")
    model.write_text(fixed)
    t.call("proposal","git","diff")
    t.call("recheck",*args,"p27_family")
    verify.write_text(original)
    t.call("valid",*args,"decode_is_total_and_reencode_reproduces_the_input")
    model.write_text(fixed+test)
    t.call("repaired",*suite,"p27_roundtrip","--","--nocapture")
    model.write_text(fixed)
    t.call("suite",*suite)
    t.snapshot("final")


if __name__=="__main__":
    mode = sys.argv[1]
    with tempfile.TemporaryDirectory() as tmp:
        run(Trial(Path(tmp),*(DB if mode=="candidate" else INTRO),single=mode!="prior"),mode)
