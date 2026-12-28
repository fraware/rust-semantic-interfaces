import unittest

from audit import read_native, verification


class LogTests(unittest.TestCase):
    def setUp(self):
        self.cases = [dict(name="example",types=["u8"],
                           rows={key:[[3]] for key in ("native","kit","property")})]
        self.out = ("P297 0 native 0 true\nP297 0 kit 0 false\nP297 0 property 0 true\n"
                    "test result: ok. 1 passed; 0 failed;\n")
        self.err = ("P297_BEGIN 0 native 0\nP297_BEGIN 0 kit 0\n"
                    "thread 'case' panicked at src/api.rs:21:8:\n"
                    "attempt to add with overflow\nP297_BEGIN 0 property 0\n")

    def test_caught_panics_are_discrepancies(self):
        report = read_native(self.out,self.err,self.cases,True)
        self.assertEqual(report["kit"]["hits"][0]["panic"][0],"src/api.rs:21:8")
        self.assertFalse(report["native"]["hits"])

    def test_duplicate_and_absent(self):
        for out in (self.out+"P297 0 kit 0 false\n",self.out.split("\n",1)[1]):
            with self.assertRaises(ValueError):
                read_native(out,self.err,self.cases,True)

    def test_missing_diagnostic(self):
        with self.assertRaises(ValueError):
            read_native(self.out,self.err.replace("panicked","exited"),self.cases,True)

    def test_timeout_and_build_error(self):
        self.assertEqual(verification("",124)["state"],"timeout")
        self.assertEqual(verification("error compiling",1)["state"],"unresolved")

    def test_unreached_return(self):
        self.assertEqual(verification("VERIFICATION:- SUCCESSFUL",0)["state"],"unresolved")

    def test_silent_panic_conflict(self):
        with self.assertRaises(ValueError):
            read_native(self.out.replace("false","true"),self.err,self.cases,True)

    def test_missing_case_from_both_channels(self):
        with self.assertRaises(ValueError):
            read_native(self.out.split("\n",1)[1],self.err.split("\n",1)[1],self.cases,True)

    def test_failed_checks_need_location(self):
        self.assertEqual(verification("VERIFICATION:- FAILED\nFailed Checks: overflow",1)["state"],
                         "unresolved")
