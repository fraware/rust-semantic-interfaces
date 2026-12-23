"""Compile generated probes with rustc. Check observed values, not just emitted strings."""
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

from domains import emit_structured, TRIALS


def challenge(source, *, optimized=False, failure=False):
    meta, test = emit_structured(source.encode(), "property")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/"source.rs"
        path.write_text(source+test)
        cmd = ["rustc", "--edition=2021", "--test", str(path), "-o", "probe"]
        if optimized:
            cmd.append("-O")
        p = subprocess.run(cmd, cwd=tmp, capture_output=True, text=True, timeout=60)
        if p.returncode:
            raise AssertionError(p.stderr)
        run = subprocess.run(["./probe","--nocapture"], cwd=tmp, capture_output=True,
                             text=True, timeout=15)
        if (run.returncode != 0) != failure:
            raise AssertionError(run.stdout+run.stderr)
        return meta, run.stdout, run.stderr


# Controls test native constructors. Kani need not be installed for these tests.
def proof(body, definitions=""):
    return definitions+"\n#[cfg(kani)]\n#[kani::proof]\nfn property() {\n"+body+"\n}\n"


class Domains(unittest.TestCase):
    def test_nested(self):
        src = proof("""
            let packet: Packet = kani::any();
            match packet.tag {
                Tag::Empty => { assert!(true); }
                Tag::Byte(b) => { assert!(u16::from(b) < 256); }
                Tag::Named { code } => { assert!(code <= u16::MAX); }
            }
            if packet.data.is_none() { assert!(true); }
            if let Some(items) = packet.data {
                if items.is_empty() { assert!(true); }
                if items.len() == 8 { assert!(true); }
                assert!(items.len() <= 8);
            }
            if packet.pair.0 != packet.pair.1 { assert!(true); }
        """, """
            struct Pair(pub u8, u8);
            enum Tag { Empty, Byte(u8), Named { code: u16 } }
            struct Packet { tag: Tag, data: Option<Vec<u16>>, pair: Pair }
        """)
        meta, out, _ = challenge(src)
        self.assertEqual(meta["shapes"], ["enum","option","struct","vector"])
        self.assertEqual(meta["trials"], TRIALS)
        self.assertIn("P28 completed 512 hits", out)
        hits = [int(x) for x in re.search(r"hits \[(.+)\]",out)[1].split(", ")]
        self.assertEqual(len(hits), 8)
        self.assertTrue(all(hits))
        self.assertEqual(sum(hits[:3]), 512)
        self.assertEqual(hits[3]+hits[6], 512)
        self.assertEqual(out.split("hits ")[1].splitlines()[0],
                         challenge(src, optimized=True)[1].split("hits ")[1].splitlines()[0])

    def test_lengths_and_assumption(self):
        src = proof("""
            const N: usize = 13;
            let data: [u16; N] = kani::any();
            let index: usize = kani::any();
            kani::assume(index < N);
            assert_eq!(data[index], data[index]);
        """)
        _, out, _ = challenge(src)
        hits = int(re.search(r"hits \[(\d+)\]",out)[1])
        self.assertTrue(0 < hits < TRIALS)

    def test_boolean_with_array(self):
        _, out, _ = challenge(proof("""
            let x: [u8; 3] = kani::any();
            let flag: bool = kani::any();
            if flag { assert_eq!(x.len(), 3); }
            else { assert_eq!(x.len(), 3); }
        """))
        self.assertRegex(out, r"hits \[[1-9]\d*, [1-9]\d*\]")

    def test_float_bits(self):
        _, out, _ = challenge(proof("""
            let x: [f32; 3] = kani::any();
            if x[0].is_nan() { assert!(true); }
            if x[0].to_bits() == 0x80000000 { assert!(true); }
            if x[0].is_subnormal() { assert!(true); }
            if x[0].is_infinite() { assert!(true); }
        """))
        self.assertRegex(out, r"hits \[[1-9]\d*(, [1-9]\d*){3}\]")

    def test_explicit_vector(self):
        src = Path(__file__).with_name("control.rs").read_text()
        meta, out, _ = challenge(src)
        self.assertEqual(meta["explicit_vec_bounds"], {"1": 3})
        self.assertRegex(out, r"hits \[[1-9]\d*(, [1-9]\d*){3}\]")
        with self.assertRaises(ValueError):
            emit_structured(src.replace("u8, 3>", "u8, 9>").encode(), "property")

    def test_negative_control(self):
        _, out, err = challenge(proof("""
            let items = kani::any::<Vec<Option<u8>>>();
            assert!(items.len() < 8);
        """), failure=True)
        self.assertIn("P28 witness", out)
        self.assertIn("active 1", out)
        self.assertIn("assertion failed", err)

    def test_rejections(self):
        for ty, defs in [
            ("Vec<Vec<Vec<Vec<u8>>>>",""), ("[u8;513]",""), ("[u8;OTHER]",""),
            ("Phantom", ""), ("Loop","struct Loop { next: Loop }"),
            ("Token", "struct Token<T> { value: T }"),
            ("Guarded", "enum Guarded { #[cfg(test)] A, B }"),
            ("Clash", "struct Clash; struct Clash;"),
        ]:
            with self.subTest(ty=ty), self.assertRaises(ValueError):
                emit_structured(proof("let x: "+ty+" = kani::any(); assert!(true);",defs).encode(),
                                "property")

    def test_conditional_and_hidden(self):
        for body in ("if true { let x: [u16;2] = kani::any(); }",
                     "let v: Vec<u8> = kani::any(); let x = kani::any();",
                     "let p29_seed: [u16;1] = kani::any();"):
            with self.subTest(body=body), self.assertRaises(ValueError):
                emit_structured(proof(body+" assert!(true);").encode(),"property")
