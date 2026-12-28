"""Negative controls exercise the original transcript rules as well as the graph."""
import unittest
from evidence import COMPLETE, decision, extract, native
from graph import graph, partition

LOG = """Checking harness demo::run...
Check 1: a.assertion.1
 - Status: SUCCESS
 - Description: "assertion"
Check 2: a.cover.1
 - Status: SATISFIED
 - Description: "P26 model"
SUMMARY:
 ** 0 of 1 failed
 ** 1 of 1 cover properties satisfied
VERIFICATION:- SUCCESSFUL
"""+COMPLETE+"\n"


class Controls(unittest.TestCase):
    def test_paired(self):
        for reader in (decision,native):
            for log,rc,expect in [(LOG,0,"accept"),(LOG,124,"unresolved"),
                                  (LOG+LOG,0,"unresolved"),("",0,"unresolved"),
                                  (LOG.replace("SATISFIED","UNREACHABLE"),0,"require evidence"),
                                  (LOG.replace("demo::run","other"),0,"unresolved"),
                                  (LOG.replace("P26 model","different"),0,"require evidence")]:
                with self.subTest(reader=reader,rc=rc,expect=expect):
                    self.assertEqual(reader(log,rc,"run","P26 model"),expect)

    def test_duplicate_witness(self):
        log = LOG.replace("Check 2:",'Check 2: b.cover.1\n - Status: SATISFIED\n - Description: "P26 model"\nCheck 3:')
        self.assertEqual(decision(log,0,"run","P26 model"),"unresolved")

    def test_mismatch(self):
        meta = [{"proof_harnesses":[{"pretty_name":"demo::run","attributes":{"stubs":[]}}]}]
        with self.assertRaises(ValueError):
            graph(LOG,0,"run",meta,{"stubs":[["target","model"]]})

    def test_feasibility(self):
        a = extract(LOG,0,"run")
        b = extract(LOG.replace("SATISFIED","UNREACHABLE"),0,"run")
        self.assertEqual(partition(a,a,b,"model"),"unknown")
        for r in (a,b):
            r["covers"]["P26 feasible"] = ["SATISFIED"]
        self.assertEqual(partition(a,a,b,"model"),"partial")
        self.assertEqual(partition(a,a,a,"model"),"witness in each")
        del b["covers"]["P26 model"]
        self.assertEqual(partition(a,a,b,"model"),"unknown")

    def test_truncation(self):
        self.assertEqual(extract(LOG.replace("Check 2","Check 3"),0,"run")["status"],"incomplete")
        self.assertEqual(extract(LOG.split("Check 2")[0],0,"run")["status"],"unresolved")
