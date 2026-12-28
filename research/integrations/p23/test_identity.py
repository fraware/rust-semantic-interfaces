"""P23 regression tests. No compiler installation required."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from compatkit.identity import FIELDS, decision, history, load, main


class IdentityTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "case.rs"
        self.source.write_bytes(b"struct T;\n")
        self.raw = self.root / "calls.tsv"
        self.row = dict(zip(FIELDS, ("case.rs", "0", "1", "case.rs", "0", "1", "f",
                                     "D0:5", "item", "D0:5", "N1", "", "u8"), strict=True))
        self.raw.write_text("\t".join(FIELDS)+"\n"+"\t".join(self.row.values())+"\n")

    def test_context(self):
        for key, value in (("args", "N2"), ("instance", "D1:2[]"), ("result", "u16"),
                           ("declaration", "D1:2"), ("body", "D1:2")):
            self.assertEqual(decision(self.row, dict(self.row, **{key:value})), "changed")

    def test_unknown(self):
        for key, value in (("dispatch", "indirect"), ("body", "?"), ("args", "external[]"),
                           ("result", "array(?;3)"), ("dispatch", "deferred")):
            self.assertEqual(decision(self.row, dict(self.row, **{key:value})), "unknown")

    def test_intermediate(self):
        a = load(self.source, self.raw)
        b = (a[0], {k:dict(r, args="N2") for k,r in a[1].items()})
        result, = history([a,b,a])
        self.assertEqual(result["edges"], ["changed", "changed"])
        self.assertEqual(result["endpoints"], "match")

    def test_missing(self):
        a = load(self.source, self.raw)
        result, = history([a,(a[0],{})])
        self.assertEqual(result["edges"], ["unknown"])

    def test_external(self):
        other = dict(self.row, declaration="external", body="external")
        self.assertEqual(decision(other, other), "unknown")
        self.assertEqual(decision(self.row, other), "provider_change")

    def test_drift(self):
        a = load(self.source, self.raw)
        self.source.write_bytes(b"struct U;\n")
        with self.assertRaises(ValueError):
            history([a,load(self.source, self.raw)])

    def test_duplicate(self):
        self.raw.write_text(self.raw.read_text()+"\t".join(self.row.values())+"\n")
        with self.assertRaises(ValueError):
            load(self.source, self.raw)

    def test_bad_span(self):
        self.raw.write_text(self.raw.read_text().replace("D0:5", "D0:22"))
        with self.assertRaises(ValueError):
            load(self.source, self.raw)

    def test_corruption(self):
        meta = dict(source=hashlib.sha256(self.source.read_bytes()).hexdigest(),
                    observations=hashlib.sha256(self.raw.read_bytes()).hexdigest())
        (self.root / "capture.json").write_text(json.dumps(meta))
        self.raw.write_text(self.raw.read_text().replace("N1", "N2"))
        with patch("sys.argv", ["identity",str(self.root),str(self.root)]):
            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                main()


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.plan = {"a":dict(participant="1", arm="kit"), "b":dict(participant="2", arm="native")}
        self.grades = {k:dict(expected="preserve", validated=True) for k in self.plan}
        self.logs = {k:[dict(arm=v["arm"], case=k, budget=1800, failed_attempts=0,
                             elapsed=25, duration=25, action="preserve")]
                     for k,v in self.plan.items()}

    def score(self):
        from integrations.p23.sessions import summarize
        return summarize(self.plan, self.grades, self.logs)

    def test_unresolved(self):
        self.logs["b"][0]["action"] = "unresolved"
        self.assertEqual(self.score()["native"]["mean_capped_seconds"], 1800)
        self.assertEqual(self.score()["kit"]["mean_capped_seconds"], 25)

    def test_failed_validation(self):
        self.grades["a"]["validated"] = False
        self.assertEqual(self.score()["kit"]["correct"], 0)

    def test_repeat(self):
        self.plan["b"]["participant"] = "1"
        with self.assertRaises(ValueError):
            self.score()

    def test_missing(self):
        self.grades.pop("b")
        with self.assertRaises(ValueError):
            self.score()
