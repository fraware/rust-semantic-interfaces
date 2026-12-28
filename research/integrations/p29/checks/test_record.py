"""Corrupt one part of a real probe at a time, independently of digest checks."""
import json
import unittest
import zipfile

from audit import DATA, check_probe


class Evidence(unittest.TestCase):
    def setUp(self):
        z = zipfile.ZipFile(DATA/"revised-logical.zip")
        self.addCleanup(z.close)
        self.z = z
        self.entry, = [e for e in json.loads(z.read("inventory.json"))
                       if e.get("inputs") == ["[u8;14]"]]
        self.result = json.loads(z.read("observations.json"))[self.entry["key"]]
        self.commands = {c["label"]: c for c in json.loads(z.read("commands.json"))}

    def check(self):
        check_probe(self.z, self.commands, self.entry, self.result)

    def test_false_success(self):
        for mode in ("plain", "traced"):
            self.result[mode]["hits"][0] = 1
        with self.assertRaisesRegex(ValueError, "hits"):
            self.check()

    def test_wrong_region(self):
        self.result["functions"][0]["line"] = 1000000
        with self.assertRaisesRegex(ValueError, "region"):
            self.check()

    def test_mismatch(self):
        self.result["traced"]["trials"] += 1
        with self.assertRaisesRegex(ValueError, "disagreement"):
            self.check()

    def test_swapped_program(self):
        self.entry["program"] = "0"*64
        with self.assertRaisesRegex(ValueError, "source"):
            self.check()

    def test_unreached(self):
        self.check()
        self.assertEqual(self.result["plain"]["hits"], [0, 0])
        self.assertEqual(self.result["guided"]["plain"]["hits"], [0, 0])
        names = {x["function"] for x in self.result["functions"]}
        self.assertIn("decode_row", names)
        self.assertNotIn("encode_row", names)
