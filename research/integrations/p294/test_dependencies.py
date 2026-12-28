import unittest

from audit import Logs, trace
from deps import analyze


class DependencyTests(unittest.TestCase):
    def test_separate_sites_and_assumption(self):
        graph, _ = analyze(b"""
            const LIMIT:u8 = 3;
            fn allowed(x:u8)->bool { x < LIMIT }
            fn source()->u8 { 1 }
            fn extra()->u8 { 2 }
            #[kani::proof] fn check() {
                let x = source();
                let _unused = extra();
                assert!(x > 0);
                kani::assume(allowed(x));
                if x != 0 { assert_eq!(3, 3); }
            }
        """)
        a, b = graph["sites"].values()
        self.assertEqual(a["data"], ["source"])
        self.assertEqual(a["control"], [])
        self.assertEqual(b["control"], ["LIMIT", "allowed", "source"])
        self.assertEqual(b["data"], [])

    def test_loop_carried_value(self):
        graph, _ = analyze(b"""
            fn next()->u8 { 2 }
            #[test] fn rows() {
                let mut last = 0;
                for _ in 0..2 { assert!(last < 4); last = next(); }
            }
        """)
        self.assertEqual(graph["sites"]["rows/1"]["data"], ["next"])

    def test_reject_ambiguous_names(self):
        with self.assertRaises(ValueError):
            analyze(b"mod a {fn f(){}} mod b {fn f(){}}")

    def test_reject_invalid_rust_syntax(self):
        with self.assertRaises(ValueError):
            analyze(b"fn missing(")

    def test_reject_wrong_digest(self):
        with self.assertRaisesRegex(ValueError, "native"):
            Logs("native", {"archive": "0"*64})

    def test_reject_truncated_or_unknown_trace(self):
        for log in ["SITE npc_scale_table/1 true", "SITE unknown/1 false"]:
            with self.assertRaises(ValueError):
                trace(log, {"npc_scale_table/1": {}})
