from pathlib import Path
import tempfile
import unittest
from check import parse

class RootAuditTests(unittest.TestCase):
    def parse(self,lines):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"test.tsv"
            p.write_text("\n".join(lines)+"\n")
            return parse(p)
    def test_exact_row(self):
        self.assertEqual(len(self.parse(["WORKLIST_ROOT\tx\tfalse\ttrue\tfalse\t1\t0\t0\t1\t0\t1\t0\t1\t0"])),1)
    def test_no_false_negative(self):
        with self.assertRaises(ValueError):
            self.parse(["WORKLIST_ROOT\tx\ttrue\tfalse\ttrue\t1\t0\t1\t0\t0\t1\t1\t0\t0"])
    def test_no_oracle_divergence(self):
        with self.assertRaises(ValueError):
            self.parse(["WORKLIST_ROOT\tx\tfalse\tfalse\ttrue\t1\t0\t1\t0\t0\t1\t1\t0\t0"])
    def test_missing_counter(self):
        with self.assertRaises(ValueError):
            self.parse(["WORKLIST_ROOT\tx\tfalse\tfalse\tfalse\t1\t0\t1\t0\t0\t1\t0\t1"])
    def test_duplicate(self):
        s="WORKLIST_ROOT\tx\tfalse\tfalse\tfalse\t1\t0\t1\t0\t0\t1\t0\t1\t0"
        with self.assertRaises(ValueError):
            self.parse([s,s])

if __name__=="__main__":
    unittest.main()
