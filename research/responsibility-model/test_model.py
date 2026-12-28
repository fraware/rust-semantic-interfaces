import unittest
from model import *

class PlacementTests(unittest.TestCase):
    def test_graph_and_closure(self):
        check_graph()
        self.assertIsNone(evaluate({"new_reduce"}))
        self.assertIsNone(evaluate({"instantiate"}))
        with self.assertRaises(ValueError):
            evaluate({"imaginary"})
    def test_named_designs(self):
        a=evaluate(set())
        b=evaluate({"retained"})
        self.assertEqual(a["metrics"]["privileged_consumer_nodes"],5)
        self.assertEqual(b["metrics"]["privileged_consumer_nodes"],4)
        self.assertEqual(b["exports"],["retained"])
        self.assertEqual(b["requests"],["owner"])
        p=evaluate(set(NODES))
        self.assertEqual(p["exports"],sorted(TASKS))
        self.assertEqual(p["requests"],["context","owner"])
        self.assertEqual(p["metrics"]["producer_policy_nodes"],2)
    def test_strict_design(self):
        rows=list(enumerate_designs())
        strict=constrained(rows,privileged_consumer_nodes=0,producer_policy_nodes=0)
        self.assertEqual(len(strict),1)
        self.assertEqual(strict[0]["provider"],sorted(set(NODES)-TASKS))
        self.assertEqual(strict[0]["exports"],["inline_kind","raw_const_param","sub_flags"])
        self.assertEqual(strict[0]["requests"],["context","owner"])
    def test_frontier(self):
        rows=list(enumerate_designs())
        self.assertEqual(len({tuple(r["provider"]) for r in rows}),len(rows))
        f=frontier(rows)
        self.assertTrue(f)
        self.assertTrue(all(not any(dominates(s,r) for s in rows) for r in f))
        self.assertTrue(all(r in f or any(dominates(s,r) for s in f) for r in rows))

if __name__=="__main__":
    unittest.main()
