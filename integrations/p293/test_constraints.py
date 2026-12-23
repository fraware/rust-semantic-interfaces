"""Exercise unchanged assumptions on generated native Rust, including rejected paths."""
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from constraints import generate
from symbolic import recover


def source(body, definitions=""):
    return (definitions+"\n#[cfg(kani)]\n#[kani::proof]\nfn check() {\n"+body+"\n}\n").encode()


def run(raw, failure=False):
    projected, history = recover(raw, "check")
    meta,test = generate(projected, "check")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/"test.rs"
        path.write_bytes(raw + test.encode())
        build = subprocess.run(["rustc","--edition=2021","--test",path,"-o","probe"],
                               cwd=tmp, capture_output=True, timeout=60, text=True)
        if build.returncode:
            raise AssertionError(build.stderr)
        p = subprocess.run(["./probe","--nocapture"],cwd=tmp,capture_output=True,timeout=10,text=True)
        if failure:
            if not p.returncode or "P28 witness" not in p.stdout or "active 1" not in p.stdout:
                raise AssertionError(p.stdout+p.stderr)
            return
        if p.returncode:
            raise AssertionError(p.stdout+p.stderr)
        match = re.search(r"P28 completed 512 hits \[([0-9, ]+)\]",p.stdout)
        return meta,history,[int(x) for x in match[1].split(", ")]


class Constraints(unittest.TestCase):
    def test_standalone_emitter(self):
        from emit import emit
        from derive import digest
        raw = source("""
            let bytes: [u8;2] = kani::any();
            let n: usize = kani::any();
            kani::assume(n <= bytes.len());
            assert!(n <= 2);
        """)
        meta, test = emit(raw, "check")
        self.assertEqual(meta["source_sha256"], digest(raw))
        self.assertEqual(meta["generated"], digest(test.encode()))
        self.assertEqual(meta["edits"], 1)
        self.assertIn("if !(n <= bytes.len())",test)

    def test_collection(self):
        meta,_,hits = run(source("""
            let data = kani::vec::any_vec::<u8, 7>();
            let count: usize = kani::any();
            let index: usize = kani::any();
            kani::assume(1 <= count && count <= data.len());
            kani::assume(index < count);
            assert_eq!(data[index], data[index]);
        """))
        self.assertEqual(meta["edits"], 2)
        self.assertTrue(300 < hits[0] < 512)  # empty collections still reject

    def test_field(self):
        _,_,hits = run(source("""
            let packet: Packet = kani::any();
            kani::assume(packet.index < packet.data.len());
            assert!(packet.index < 6);
        ""","struct Packet { data: [u8;6], index: usize }"))
        self.assertEqual(hits,[512])

    def test_infeasible(self):
        _,_,hits = run(source("""
            let buf: [u8;3] = kani::any();
            let n: usize = kani::any();
            kani::assume(n >= 5 && n <= buf.len());
            assert!(false);
        """))
        self.assertEqual(hits,[0])

    def test_alternate_guard(self):
        meta,_,hits = run(source("""
            let sample: [u8;6] = kani::any();
            if sample[0] == b'~' { assert_eq!(sample[0],126); }
            else { assert_ne!(sample[0],126); }
        """))
        self.assertEqual(meta["facts"]["bytes"],[126])
        self.assertTrue(all(hits))
        self.assertEqual(sum(hits),512)

    def test_helper(self):
        raw = source("""
            let r = make();
            if let Some(v) = r {
                if v.x != v.y { assert_ne!(v.x,v.y); }
            } else { assert!(true); }
        ""","""
            struct Point { x:u16, y:u16 }
            #[cfg(kani)]
            fn make() -> Option<Point> {
                if kani::any() { Some(Point{x:kani::any(),y:kani::any()}) } else { None }
            }
        """)
        # A cfg attribute on a standalone helper is deliberately unsupported.
        with self.assertRaises(ValueError):
            recover(raw, "check")
        raw = raw.replace(b"#[cfg(kani)]\n            fn",b"fn")
        projected,records = recover(raw,"check")
        self.assertIn(b"let r: Option<Point>",projected)
        self.assertEqual(len(records),1)

    def test_inline(self):
        _,records,hits = run(source("""
            let option: Option<u16> = if kani::any() { Some(kani::any()) } else { None };
            if option.is_some() { assert!(true); } else { assert!(true); }
        """))
        self.assertEqual(len(records),1)
        self.assertEqual(sum(hits),512)
        self.assertTrue(all(hits))

    def test_refuse_changed_helper(self):
        for body in ("if kani::any() { Some(42) } else { None }",
                     "if kani::any() { None } else { Some(kani::any()) }",
                     "if kani::any() { Some(kani::any()+1) } else { None }"):
            raw = source("let r = make(); assert!(true);",
                         "fn make() -> Option<u16> {"+body+"}")
            with self.assertRaises(ValueError):
                recover(raw, "check")

    def test_conditional_restriction_stays_local(self):
        meta,_,hits = run(source("""
            let values: [u8;2] = kani::any();
            let n: usize = kani::any();
            if values[0] == 0 { kani::assume(n < 2); }
            if n > 2 { assert_ne!(values[0],0); }
        """))
        self.assertEqual(meta["facts"]["local"], ["n < 2"])
        self.assertEqual(meta["edits"], 0)
        self.assertGreater(hits[0],0)

    def test_partial_loop(self):
        meta,_,hits = run(source("""
            let b: [u8;4] = kani::any();
            let mut j = 0;
            while j < 2 { kani::assume(b[j].is_ascii_digit()); j += 1; }
            assert!(true);
        """))
        self.assertEqual(meta["edits"],0)
        self.assertEqual(hits,[0])

    def test_preserve_failure(self):
        run(source("""
            let b: [u8;4] = kani::any();
            let mut j = 0;
            while j < 4 {
                kani::assume(b[j].is_ascii_digit());
                j += 1;
            }
            assert!(!b[0].is_ascii_digit());
        """),failure=True)
