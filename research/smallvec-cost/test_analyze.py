"""Small deterministic tests for the statistical gate."""
import importlib.util
import itertools
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("analysis", Path(__file__).with_name("analyze.py"))
a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)


class AnalysisTests(unittest.TestCase):
    def blocks(self):
        return {i: {"order": order, "timings": {arm: {phase: {m: v for m in a.METRICS}
                 for phase in a.PHASES} for arm,v in zip(a.ARMS,(2,3,4))}}
                for i,order in a.ORDERS.items()}

    def test_frozen_campaign_identity(self):
        self.assertEqual(a.CAMPAIGNS["primary"][0], 50465403993)
        self.assertEqual(a.CAMPAIGNS["duplicate"][0], 50465453642)
        self.assertNotEqual(a.CAMPAIGNS["primary"][1], a.CAMPAIGNS["duplicate"][1])

    def test_exact_ratio(self):
        x=a.estimates(self.blocks())["cold"]["wall_s"]
        self.assertAlmostEqual(x["C/B"]["median_paired_ratio"],4/3)
        self.assertEqual(x["C/A"]["median_paired_difference"],2)
        self.assertEqual(x["C/A"]["descriptive_bootstrap_percentile_95"],[2,2])

    def test_missing_block(self):
        blocks=self.blocks()
        del blocks[1]
        with self.assertRaises(ValueError):
            a.estimates(blocks)

    def test_bad_order(self):
        blocks=self.blocks()
        blocks[1]["order"]=blocks[2]["order"]
        with self.assertRaises(ValueError):
            a.estimates(blocks)


if __name__ == "__main__":
    unittest.main()
