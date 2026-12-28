"""Compile a disposable generated challenge and test rejection boundaries."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from obligation import emit

SOURCE = b"""
#[kani::proof]
fn check() {
    let buf: [u8; 2] = kani::any();
    kani::assume(buf[0] != 0);
    if buf[0] == 229 {
        assert_eq!(buf[0], 0xe5);
    }
    kani::assert(buf[0] > 0, "assumption {retained}");
}
"""


class EmissionTests(unittest.TestCase):
    def test_fixed_width(self):
        meta, test = emit(SOURCE, "check")
        self.assertFalse(meta["widening_enabled"])
        self.assertIn(229, meta["byte_seeds"])
        self.assertNotIn("P28_N", test)
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp)/"challenge.rs"
            src.write_text(test)
            subprocess.run(["rustc", "--edition=2021", "--test", src, "-o", "probe"],
                           cwd=tmp, check=True, timeout=60)
            result = subprocess.run(["./probe", "--nocapture"], cwd=tmp, check=True,
                                    env=dict(os.environ, P28_EXTENDED="1"),
                                    text=True, capture_output=True, timeout=15)
            self.assertRegex(result.stdout, r"P28 completed \d+ hits \[[1-9]\d*, [1-9]\d*\]")

    def test_opt_in_widening(self):
        meta, test = emit(SOURCE, "check", widen=True)
        self.assertTrue(meta["widening_enabled"])
        self.assertIn("visit!(10)", test)

    def test_unsupported(self):
        for source in (b"#[kani::stub(f, g)]\n"+SOURCE, SOURCE+SOURCE,
                       SOURCE.replace(b"assert_eq!", b"debug_assert_eq!"),
                       SOURCE.replace(b"kani::assume", b"kani::unknown")):
            with self.assertRaises(ValueError):
                emit(source, "check")
