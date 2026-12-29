"""Cross-check all feature subsets on a separate exhaustive model grid."""
from itertools import product
import unittest

from resources import parse
from sites import check_site, probe


class Resources(unittest.TestCase):
    def test_inventory(self):
        with self.assertRaises(ValueError):
            parse(b"")
        with self.assertRaises(ValueError):
            parse(b"Rc,1,1,0,0,0,7,2,0,0,0,0,1\n" * 2)

    def test_sites(self):
        site = {"kind": "Arc", "line": 1, "url": "fixture"}
        self.assertEqual(check_site(site, "repeat(Arc::new(x))\n.take(n)"), [])
        with self.assertRaises(ValueError):
            check_site(site, "repeat(Arc::new(x))")
        self.assertIn("Rc::", probe("collect", "Rc")[0])

    def test_all_subsets(self):
        samples = []
        for k, left, aliases, weak in product(range(5), range(5), range(3), range(3)):
            obs = (bool(aliases), k + left == 0, left == 0, bool(weak),
                   k + left > 1, k > 1, k == 0)
            released = not (left or aliases)
            recovered = released and k != 0
            samples.append((obs, (released, recovered, recovered and not weak)))
        for keep in product((False, True), repeat=7):
            table = {}
            sufficient = True
            for obs, output in samples:
                key = tuple(x for x, chosen in zip(obs, keep) if chosen)
                if table.setdefault(key, output) != output:
                    sufficient = False
                    break
            self.assertEqual(sufficient, keep[0] and keep[2] and keep[3] and (keep[1] or keep[6]))
