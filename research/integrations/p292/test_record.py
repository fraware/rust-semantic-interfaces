"""Adversarial changes to the final archived records, below the ZIP digest layer."""
import json
import unittest
import zipfile

from recheck import DATA, probe


class Evidence(unittest.TestCase):
    def setUp(self):
        self.z = zipfile.ZipFile(DATA/"final-mudcrab.zip")
        self.addCleanup(self.z.close)
        self.entry, = [e for e in json.loads(self.z.read("inventory.json"))
                       if e.get("harness") == "the_heading_is_always_kept"]
        self.obs = json.loads(self.z.read("observations.json"))[self.entry["key"]]
        self.commands = {c["label"]: c for c in json.loads(self.z.read("commands.json"))}

    def check(self):
        probe(self.z, self.commands, self.entry, self.obs)

    def test_disagree(self):
        self.obs["traced"]["hits"][0] -= 1
        with self.assertRaisesRegex(ValueError, "divergent"):
            self.check()

    def test_wrong_budget(self):
        for mode in ("plain","traced"):
            self.obs[mode]["trials"] = 1024
        with self.assertRaisesRegex(ValueError, "schedule"):
            self.check()

    def test_false_location(self):
        self.obs["functions"][0]["line"] = 10**8
        with self.assertRaisesRegex(ValueError, "region"):
            self.check()

    def test_missing_site(self):
        self.entry["sites"].pop()
        with self.assertRaisesRegex(ValueError, "shape"):
            self.check()

    def test_unmatched_program(self):
        self.entry["program"] = "0"*64
        with self.assertRaisesRegex(ValueError, "source"):
            self.check()
