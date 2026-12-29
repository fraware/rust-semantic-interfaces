"""Check the compiler adapter independently of installed Rust toolchains."""
import hashlib
from pathlib import Path
import tempfile
import unittest

from compatkit.compiler import observe, prepare
from compatkit.schema import read_plan


class CompilerTest(unittest.TestCase):
    def test_snapshot(self):
        with tempfile.TemporaryDirectory() as work:
            source = Path(work) / "my library.rs"
            source.write_bytes(b"#![no_std]")
            out = Path(work) / "trial"
            plan = read_plan(prepare(source, "1.80.0", "1.81.0", "2021", out))
            source.unlink()
            self.assertEqual((out / "lib.rs").read_bytes(), b"#![no_std]")
            for item in plan.inputs:
                self.assertEqual(item.sha256, hashlib.sha256((out / item.path).read_bytes()).hexdigest())
            with self.assertRaises(FileExistsError):
                prepare(out / "lib.rs", "stable", "beta", "2021", out)

    def test_accepted(self):
        self.assertEqual(observe(0, b""), {"accepted": True, "error_codes": []})

    def test_coded_rejection(self):
        error = b'{"level":"error","code":{"code":"E0658"}}\n'
        self.assertEqual(observe(1, error * 2), {"accepted": False, "error_codes": ["E0658"]})

    def test_unavailable(self):
        for status, log in [(1, b""), (1, b"missing"), (1, b'{"level":"error"}'),
                            (101, b""), (-9, b""), (1, b'{"level":"warning","code":{"code":"E0658"}}')]:
            with self.subTest(status=status, log=log), self.assertRaises(ValueError):
                observe(status, log)
