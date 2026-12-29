"""Exhaustive small design checks. These are synthetic inputs."""
from itertools import product
import unittest

from field import randomization, summarize


class FieldTests(unittest.TestCase):
    def test_exact(self):
        for ds in ([0], [1, 1, 1], [-1, 0, 0, 3], [3, -7, 7, 9, 1]):
            totals = [sum(a*b for a, b in zip(ds, signs)) for signs in product([-1, 1], repeat=len(ds))]
            self.assertEqual(randomization(ds), {"assignments": len(totals),
                             "extreme": sum(abs(x) >= abs(sum(ds)) for x in totals)})
        self.assertIsNone(randomization([1]*21))

    def test_censoring(self):
        ok = dict(status="complete", error=False, missed=False, escalated=False)
        partial = dict(full=ok, reduced=dict(status="missing"), reduced_minus_full_seconds=None)
        result = summarize([partial, dict(full=ok, reduced=ok, reduced_minus_full_seconds=-3)])
        self.assertIsNone(result["sharp_null"])
        self.assertEqual(result["additional_missed_bounds"], [0, 1])
        self.assertEqual(result["complete"], 1)
