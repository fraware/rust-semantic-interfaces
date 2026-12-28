"""Show what the corpus-level target multiset and pass bits cannot identify."""
import json
import unittest
from zipfile import ZipFile

from compatkit.repository import calls


class Identifiability(unittest.TestCase):
    def test_silent_change(self):
        with ZipFile("evidence/p20/probes-17519035823.zip") as z:
            row, = [r for r in json.loads(z.read("results.json")) if r["id"] == "equal"]
            for field in ("rc", "value"):
                self.assertEqual(row["before"][field], row["after"][field])
            self.assertTrue(row["before"]["marker"])
            self.assertFalse(row["after"]["marker"])

    def test_swap_invisible_to_multiset(self):
        def render(targets):
            return "\n".join(f"    _{i} = {t}::f(move _0) -> [return: bb1, unwind continue];"
                             for i, t in enumerate(targets, 1))
        old = ["<X as P>", "<Y as Q>"]
        new = old[::-1]
        self.assertEqual(calls(render(old), "f"), calls(render(new), "f"))
        self.assertEqual([i for i in range(2) if old[i] != new[i]], [0, 1])
