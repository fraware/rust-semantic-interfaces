import unittest

from bind import bind
from gate import decision, digest
from run import controls


class Mapping(unittest.TestCase):
    def test_scattered(self):
        facts, data = controls()
        self.assertEqual(len(facts["sites"]),2)
        self.assertEqual(data["probe"].count(b"kani::cover!"),2)
        self.assertNotIn(b"assume(false)",data["probe"])
        self.assertIn(b"if x == 2 { kani::cover!",data["probe"])
        self.assertIn(b"if x == 3 { kani::cover!",data["probe"])

    def test_guard_changes_enlarge(self):
        _, data = controls()
        old = data["old"]
        _, marked = bind({"a":old},{"a":old.replace(b"x == 2",b"x == 1")})
        self.assertIn(b"x > 0 { kani::cover!",marked["a"])

    def test_drift(self):
        _, data = controls()
        old = data["old"]
        for new in (data["new"]+b"// drift", old.replace(b"first(",b"changed("),
                    old.replace(b"u8",b"u16"),old.replace(b"<= 2",b"<= 3"),
                    old+b"fn f(",old+b" // P296_SITE_0",old):
            with self.assertRaises(ValueError):
                bind({"a":old},{"a":new})

    def test_multiple_files(self):
        _, data = controls()
        old = {"a":data["old"],"b":b"fn next()->u8 { 3 }"}
        new = {"a":data["new"],"b":b"fn next()->u8 { 4 }"}
        facts, _ = bind(old,new)
        self.assertEqual(len(facts["sites"]),3)

    def test_two_arms(self):
        _, data = controls()
        old = data["old"]
        new = old.replace(b"{ 2 }",b"{ 11 }").replace(b"{ x }",b"{ 22 }",1)
        facts, _ = bind({"a":old},{"a":new})
        self.assertEqual(len(facts["sites"]),2)


class Prior(unittest.TestCase):
    def setUp(self):
        self.facts, _ = controls()
        self.logs = {}
        for phase in ("old","probe"):
            raw = b"Kani Rust Verifier 0.68.0 (standalone)\nCBMC 6.11.0\nChecking harness restricted...\n"
            raw += b"Check 1: restricted.assertion.1\n - Status: SUCCESS\n"
            if phase=="probe":
                for i in range(2):
                    raw += f'Check {i+2}: branch.cover.1\n - Status: UNREACHABLE\n - Description: "P296_SITE_{i}"\n'.encode()
            raw += b"VERIFICATION:- SUCCESSFUL\nComplete - 1 successfully verified harnesses, 0 failures, 1 total.\n"
            self.logs[phase] = dict(raw=raw,sha=digest(raw),context="c"*64,rc=0,sources=self.facts[phase])
        self.pin = self.logs["old"]["sha"]

    def verdict(self):
        return decision(self.facts,"restricted",self.logs,"c"*64,self.pin)

    def test_excluded(self):
        self.assertEqual(self.verdict(),"review:excluded")

    def test_no_prior(self):
        del self.logs["old"]
        self.assertTrue(self.verdict().startswith("rerun"))

    def test_wrong_pin(self):
        self.pin = "0"*64
        self.assertEqual(self.verdict(),"rerun:integrity")

    def test_bad_evidence(self):
        for phase in self.logs:
            for field,value in (("context","d"*64),("raw",b""),("sources",{}),("rc",124)):
                original = self.logs[phase][field]
                self.logs[phase][field] = value
                self.assertTrue(self.verdict().startswith("rerun"))
                self.logs[phase][field] = original

    def test_ambiguity_and_reach(self):
        p = self.logs["probe"]
        original = p["raw"]
        for a,b in [(b"UNREACHABLE",b"SATISFIED"),(b"SITE_1",b"SITE_0"),
                    (b"SITE_1",b"NONE"),(b"SUCCESSFUL",b"FAILED")]:
            p["raw"] = original.replace(a,b)
            p["sha"] = digest(p["raw"])
            self.assertTrue(self.verdict().startswith("rerun"))


class Archive(unittest.TestCase):
    def test_roundtrip(self):
        import json
        from audit import score
        result = score()
        self.assertEqual(result,json.loads(json.dumps(result)))
