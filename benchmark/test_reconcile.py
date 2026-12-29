"""Historical fixtures exercise the separate prospective log reader."""
import json
import unittest

from reconcile import ROOT, records, reconcile


class ReconcileTests(unittest.TestCase):
    def test_commands(self):
        data = json.loads((ROOT / "outcomes.json").read_text())["MIGRATION"]
        lines = ["MIGRATION " + json.dumps(r) for r in data]
        raw = "\n".join(lines)
        result = reconcile("migration", raw, raw, True)
        self.assertEqual(len(result), 5)
        self.assertFalse(any(r["conflict"] or r["incomplete"] for r in result.values()))
        with self.assertRaises(ValueError):
            records(raw, "migration")

    def test_conflicts(self):
        data = json.loads((ROOT / "coverage-rehearsal.json").read_text())
        def encode(rows):
            return "\n".join("VECTOR " + json.dumps(r) for r in rows)
        raw = encode(data)
        with self.assertRaises(ValueError):
            records(raw + "\n" + raw, "coverage", True)
        self.assertTrue(reconcile("coverage", raw, encode(data[1:]), True)["itoa"]["incomplete"])
        data[1][2]["warnings"] = 1
        self.assertTrue(reconcile("coverage", raw, encode(data), True)["itoa"]["conflict"])
        data[1][2]["observed"] = "0"*64
        with self.assertRaises(ValueError):
            records(encode(data), "coverage", True)
