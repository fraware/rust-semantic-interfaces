"""Exercise fail-closed handling with real regular-format Kani evidence."""
from pathlib import Path
import sys
import unittest
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from check import assess
from graph import target
from compatkit.modelprobe import instrument


def log(release, name):
    with ZipFile(HERE.parents[1]/"evidence/p25"/("contract-"+release+".zip")) as z:
        return "\n".join(z.read(name+"."+ext).decode() for ext in ("out","err"))


class Coverage(unittest.TestCase):
    def setUp(self):
        self.old = log("0.58.0","coverage/weak")
        self.new = log("0.65.0","coverage/weak")
        self.label = "P25 divisor reached"

    def check(self, text):
        return assess(text,0,"weak",[self.label])

    def test_satisfied(self):
        self.assertTrue(self.check(self.old)["accept"])

    def test_dropped(self):
        result = self.check(self.new)
        self.assertEqual(result["proof"],"SUCCESSFUL")
        self.assertFalse(result["accept"])
        self.assertEqual(result["covers"][self.label],"MISSING")

    def test_unsatisfied(self):
        self.assertFalse(self.check(self.old.replace("Status: SATISFIED","Status: UNSATISFIED"))["accept"])

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            self.check(self.old+self.old)

    def test_partial(self):
        with self.assertRaises(ValueError):
            self.check(self.old.split("Complete -")[0])

    def test_wrong_harness(self):
        with self.assertRaises(ValueError):
            self.check(log("0.58.0","coverage/weak_error"))

    def test_failures(self):
        result = assess(log("0.58.0","restricted/broad_contract"),1,"broad_contract",[self.label])
        self.assertFalse(result["accept"])

    def test_exit_mismatch(self):
        with self.assertRaises(ValueError):
            assess(self.old,1,"weak",[self.label])

    def test_inventory(self):
        for labels in ([],[""],[self.label,self.label]):
            with self.assertRaises(ValueError):
                assess(self.old,0,"weak",labels)


class Probes(unittest.TestCase):
    def setUp(self):
        self.source = (HERE/"case.rs").read_text()

    def test_scope(self):
        altered,original,model,marker = instrument(self.source,"weak")
        self.assertEqual((original,model),("rule","model"))
        self.assertEqual(sum(a!=b for a,b in zip(self.source.splitlines(),altered.splitlines(),strict=True)),1)
        self.assertIn(marker,altered)

    def test_unsupported(self):
        for text in (self.source*2, self.source.replace(" { false }"," { { false } }")):
            with self.assertRaises(ValueError):
                instrument(text,"weak")

    def test_wrong_attribute(self):
        with self.assertRaises(ValueError):
            instrument(self.source,"caller_contract")

    def test_no_edge(self):
        with self.assertRaises(ValueError):
            target("","dispatch","is_multiple_of")
