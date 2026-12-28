"""Separate acceptance and rejection obligations over a fixed-size wire layout."""
import tempfile
from pathlib import Path
from runner import Trial
from replay import DB

HEADER = """
#[kani::proof]
#[kani::unwind(32)]
fn p27_KIND() {
    let mut buf = [0u8; 20];
    buf[0] = 1;
    buf[1] = OP;
    buf[2] = 1;
    buf[6] = kani::any();
    buf[15] = 1;
    buf[19] = kani::any();
    let mut cursor = &buf[..];
"""
PUT = HEADER.replace("KIND","put").replace("OP","1")+"""
    let row = decode_row(&mut cursor).unwrap();
    let mut out = Vec::new();
    encode_row(&row,&mut out).unwrap();
    assert!(cursor.is_empty());
    assert_eq!(&buf[..], out.as_slice());
}
"""
DELETE = HEADER.replace("KIND","delete").replace("OP","2")+"""
    if let Ok(_) = decode_row(&mut cursor) {
        assert!(false, "P27 noncanonical deletion accepted");
    }
    kani::cover!(true, "P27 checked rejection");
}
"""
with tempfile.TemporaryDirectory() as tmp:
    t = Trial(Path(tmp),*DB,single=True)
    file = t.base/"kernel/src/model.rs"
    path = t.base/"kernel/src/verify.rs"
    path.write_text(path.read_text()+PUT+DELETE)
    needle = "2 => Op::Delete,"
    original = file.read_text()
    if original.count(needle)!=1:
        raise ValueError("ambiguous decoder")
    for mode in ("original","strict"):
        if mode=="strict":
            file.write_text(original.replace(needle,"2 if payload.is_empty() => Op::Delete,"))
        t.call(mode+"-patch","git","diff")
        for op in ("put","delete"):
            t.call(mode+"-"+op,"prlimit","--as=8500000000","--","cargo","kani","-p",
                   "logical-db","--lib","--harness","p27_"+op,timeout=85)
    t.snapshot("final")
