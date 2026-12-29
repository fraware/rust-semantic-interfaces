"""Cross-check projection discovery against exhaustive table grouping."""
import itertools
import random
import unittest

from compatkit.contracts import discover


def row(values, decision):
    return {"observations": values, "decision": decision}


class DiscoveryTests(unittest.TestCase):
    def test_conflict(self):
        self.assertEqual(discover([row({"a": 1}, True), row({"a": 1}, 1)])["collision"], [0, 1])

    def test_distinct_types(self):
        self.assertEqual(discover([row({"a": True}, False), row({"a": 1}, True)])["minimum"], 1)

    def test_constant(self):
        self.assertEqual(discover([row({"a": 1}, 0), row({"a": 2}, 0)])["minimum"], 0)

    def test_missing(self):
        with self.assertRaises(ValueError):
            discover([row({"a": 1}, True), row({"b": 1}, True)])

    def test_oracle(self):
        rng = random.Random(273)
        keys = "abcde"
        for _ in range(100):
            data = [row({k: rng.randrange(2) for k in keys}, rng.randrange(2)) for _ in range(9)]
            result = discover(data)
            for size in range(len(keys) + 1):
                valid = set()
                for subset in itertools.combinations(keys, size):
                    groups = {}
                    for sample in data:
                        signature = tuple(sample["observations"][k] for k in subset)
                        groups.setdefault(signature, set()).add(sample["decision"])
                    if all(len(x) == 1 for x in groups.values()):
                        valid.add(subset)
                if valid:
                    self.assertEqual({tuple(c["keys"]) for c in result["contracts"]}, valid)
                    for c in result["contracts"]:
                        for key, (i, j) in c["omissions"].items():
                            self.assertNotEqual(data[i]["decision"], data[j]["decision"])
                            for k in set(c["keys"]) - {key}:
                                self.assertEqual(data[i]["observations"][k], data[j]["observations"][k])
                    break
            else:
                self.assertEqual(result["status"], "insufficient")
