"""Regression tests at the experimental adapter boundary."""
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

from compatkit.direct import compare, read


class Direct(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        with ZipFile("evidence/p22/controls-0.zip") as z:
            self.a, self.b = [
                read(Path(z.extract("base-"+side+".tsv", self.root)), "identify")
                for side in ("before", "after")]

    def test_policies(self):
        for policy in ("review", "migrate"):
            events, edits = compare(self.a, self.b, policy)
            self.assertEqual([e["status"] for e in events], ["changed", "changed"])
            self.assertFalse(edits)
        _, sites = compare(self.a, self.b[::-1], "preserve")
        self.assertEqual(list(sites.values()), ["Legacy::identify"]*2)

    def test_collisions(self):
        for new in ([], self.b * 2):
            events, edits = compare(self.a, new, "preserve")
            self.assertTrue(all(e["status"] == "unmatched" for e in events))
            self.assertFalse(edits)

    def test_no_macro_edit(self):
        for r in self.a:
            r["expanded"] = "true"
        self.assertFalse(compare(self.a, self.b, "preserve")[1])

    def test_unknown(self):
        for dispatch in ("virtual", "deferred", "unknown", "shim"):
            self.a[0].update(dispatch=dispatch, implementation="")
            self.assertEqual(compare(self.a, self.a)[0][0]["status"], "indeterminate")

    def test_bad_input(self):
        bad = self.root/"invalid.tsv"
        bad.write_text("owner\tmethod\n")
        with self.assertRaises(ValueError):
            read(bad, "identify")
        with self.assertRaises(ValueError):
            compare(self.a, self.b, "auto")
