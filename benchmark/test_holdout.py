"""Check oracle domain sizes and prevent inherited failures from scoring."""
import unittest
from holdout import classify, vectors


class Comparisons(unittest.TestCase):
    def test_domains(self):
        for name, count in (("itoa", 65536), ("byteorder", 65536), ("unicode-segmentation", 3279)):
            self.assertEqual(len(dict(vectors(name))), count)
        cases = dict(vectors("unicode-segmentation"))
        self.assertEqual(cases["\u0301\u0301a\u0301"], "2")
        self.assertEqual(cases["a\u0301b"], "2")
        self.assertEqual(dict(vectors("byteorder"))["ff00"], "65280")

    def test_distinguish_coverage(self):
        clean = dict(status="pass", warnings=0, matched="pass")
        bad = dict(status="semantic_regression", warnings=0, matched="mismatch")
        self.assertEqual(classify(clean, bad), "added coverage")
        self.assertEqual(classify(clean, clean), "stable")
        self.assertEqual(classify(clean, dict(bad, matched="pass")), "harness disagreement")
        self.assertEqual(classify(bad, bad), "baseline disagreement")
        self.assertEqual(classify(clean, dict(bad, warnings=1)), "warning present")
        for reason in ("blocked", "missing"):
            self.assertEqual(classify(dict(status=reason), bad), "unevaluable")
