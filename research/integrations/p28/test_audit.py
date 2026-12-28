"""Mutation tests for the archived record and classification boundary."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest
import zipfile

from audit import DATA, audit, observation


class AuditTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)/"record"
        shutil.copytree(DATA, self.root)

    def test_inventory(self):
        (self.root/"external-hiroz.zip").unlink()
        with self.assertRaisesRegex(ValueError, "inventory"):
            audit(self.root)

    def test_tamper(self):
        with (self.root/"guided-hadris.zip").open("ab") as stream:
            stream.write(b"altered")
        with self.assertRaisesRegex(ValueError, "digest"):
            audit(self.root)

    def test_failed_attempt_cannot_be_relabelled(self):
        path = self.root/"manifest.json"
        m = json.loads(path.read_text())
        m["external-hadris"]["conclusion"] = "success"
        path.write_text(json.dumps(m))
        with self.assertRaisesRegex(ValueError, "job status"):
            audit(self.root)

    def test_wrong_panic(self):
        with zipfile.ZipFile(DATA/"calibration-codec.zip") as archive:
            with self.assertRaisesRegex(ValueError, "unconfirmed"):
                observation(archive.read("expanded.out").decode(), "index out of bounds", 101)

    def test_no_hits(self):
        out = "P28 completed 1 hits [0]\ntest result: ok. 1 passed; 0 failed;"
        self.assertEqual(observation(out, "", 0)["hits"], [0])
        for bad in (out+"\n"+out, out.replace("[0]", "[-1]"), ""):
            with self.assertRaises(ValueError):
                observation(bad, "", 0)
