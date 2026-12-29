import unittest
from localize import boundary, reduce_lines


class LocalizationTest(unittest.TestCase):
    def test_exact(self):
        for size in range(2, 15):
            for threshold in range(1, size):
                self.assertEqual(boundary(range(size), lambda n: n >= threshold),
                                 (threshold - 1, threshold))

    def test_reversal(self):
        with self.assertRaises(ValueError):
            boundary(range(4), lambda n: n % 2 == 1)

    def test_reduce(self):
        source = "head\nremove\nkeep\nremove\ntail\n"
        self.assertEqual(reduce_lines(source, lambda s: "keep" in s), "keep\n")
        with self.assertRaises(ValueError):
            reduce_lines(source, lambda s: False)
