"""Independent bounded oracle for accepted and rejected rows, including nonempty fields."""
import tempfile
from pathlib import Path
from runner import Trial
from replay import DB

PROPERTY = """
#[kani::proof]
#[kani::unwind(32)]
fn p27_partition() {
    let class: u8 = kani::any();
    kani::assume((1..=5).contains(&class));
    let op = if kani::any() {1u8} else {2u8};
    let ts: u64 = kani::any();
    let value: u8 = kani::any();
    let id_byte: u8 = kani::any();
    let mut buf = [0u8; 20];
    buf[0] = class;
    buf[1] = op;
    buf[2] = 1;
    buf[6] = id_byte;
    buf[7..15].copy_from_slice(&ts.to_le_bytes());
    buf[15] = 1;
    buf[19] = value;
    let mut cursor = &buf[..];
    let row = decode_row(&mut cursor);
    if op == 2 {
        kani::cover!(true, "P27 delete");
        assert!(row.is_err(), "P27 noncanonical deletion accepted");
    } else {
        kani::cover!(true, "P27 put");
        let row = row.expect("P27 canonical data rejected");
        assert!(cursor.is_empty());
        let mut out = Vec::new();
        encode_row(&row,&mut out).unwrap();
        assert_eq!(&buf[..], out.as_slice());
    }
}
"""

with tempfile.TemporaryDirectory() as tmp:
    t = Trial(Path(tmp),*DB,single=True)
    model = t.base/"kernel/src/model.rs"
    verify = t.base/"kernel/src/verify.rs"
    original = verify.read_text()
    verify.write_text(original+PROPERTY)
    base = model.read_text()
    needle = "2 => Op::Delete,"
    if base.count(needle)!=1:
        raise ValueError("ambiguous decoder")
    for mode,replacement in [("before",needle),("strict","2 if payload.is_empty() => Op::Delete,")]:
        model.write_text(base.replace(needle,replacement))
        t.call(mode+"-patch","git","diff")
        t.call(mode,"cargo","kani","-p","logical-db","--lib","--harness","p27_partition",timeout=240)
    verify.write_text(original)
    t.call("suite","cargo","test","--workspace",timeout=300)
    t.snapshot("final")
