"""Independent bounded oracle for accepted and rejected rows, including nonempty fields."""
import tempfile
from pathlib import Path
from runner import Trial
from replay import DB

PROPERTY = """
#[kani::proof]
#[kani::unwind(32)]
fn p27_partition() {
    let class: u8 = 1;

    let op = if kani::any() {1u8} else {2u8};
    let ts: u64 = 0;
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
        t.call(mode,"prlimit","--as=8500000000","--","cargo","kani","-p","logical-db","--lib","--harness","p27_partition",timeout=95)
    verify.write_text(original)
    exhaustive = """
#[test]
fn p27_matrix() {
    let mut cases: u64 = 0;
    for tag in 0..=u8::MAX {
        let Ok(class) = Class::from_tag(tag) else { continue };
        for ts in [0,u64::MAX] {
            for id in 0..=u8::MAX {
                for value in 0..=u8::MAX {
                    let mut wire = Vec::new();
                    encode_row(&Row::put(class,vec![id],ts,vec![value]),&mut wire).unwrap();
                    let mut src = &wire[..];
                    let row = decode_row(&mut src).unwrap();
                    assert!(src.is_empty());
                    let mut copy = Vec::new();
                    encode_row(&row,&mut copy).unwrap();
                    assert_eq!(copy,wire);
                    wire[1] = Op::Delete.wire_tag();
                    assert!(decode_row(&mut &wire[..]).is_err());
                    cases += 1;
                }
            }
        }
    }
    assert_eq!(cases,655360);
    println!("P27 pairs {cases}");
}
"""
    model.write_text(model.read_text()+exhaustive)
    t.call("matrix","cargo","test","--lib","-p","logical-db","p27_matrix","--","--nocapture")
    model.write_text(base.replace(needle,"2 if payload.is_empty() => Op::Delete,"))
    t.call("suite","cargo","test","--workspace",timeout=300)
    t.snapshot("final")
