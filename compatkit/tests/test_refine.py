"""Cross-check exact certificates and lower bounds on the selected size."""
from itertools import combinations
import random
import unittest

from compatkit.refine import dot, refine


class RefinementTests(unittest.TestCase):
    def test_fractional(self):
        result = refine({"observations": {"a": [1, 1], "b": [1, -1]}, "decision": [1, 0]})
        self.assertEqual(result["certificate"], {"scale": 2, "weights": [1, 1]})

    def test_empty(self):
        self.assertEqual(refine({"decision": [0], "observations": {"a": [2]}})["keys"], [])

    def test_bad_input(self):
        for row in ([1, 2], [True], [0.1], [10**10]):
            with self.assertRaises(ValueError):
                refine({"decision": [1], "observations": {"a": row}})

    def test_exhaustive_certificate_check(self):
        rng = random.Random(241)
        for _ in range(250):
            n, m = rng.randint(1, 7), rng.randint(1, 7)
            def vector():
                return [rng.randrange(-5, 6) for _ in range(n)]
            obs = {str(i): vector() for i in range(m)}
            goal = vector()
            result = refine({"observations": obs, "decision": goal})
            cuts = []
            for entry in result["history"]:
                x, y = entry["left"], entry["right"]
                self.assertNotEqual(dot(goal, x), dot(goal, y))
                cut = {k for k in obs if dot(obs[k], x) != dot(obs[k], y)}
                self.assertEqual(cut, set(entry["separates"]))
                self.assertTrue(cut.isdisjoint(entry["keys"]))
                cuts.append(cut)
            if result["status"] == "insufficient":
                self.assertIn(set(), cuts)
                continue
            keys = result["keys"]
            cert = result["certificate"]
            self.assertGreater(cert["scale"], 0)
            for i in range(n):
                self.assertEqual(dot([obs[k][i] for k in keys], cert["weights"]),
                                 cert["scale"] * goal[i])
            for size in range(len(keys)):
                for subset in combinations(obs, size):
                    self.assertTrue(any(c.isdisjoint(subset) for c in cuts))
