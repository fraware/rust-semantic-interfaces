"""Tests of the harness only; synthetic diagnostics are not Rust observations."""
import json
from pathlib import Path
import unittest
from run import classify, load_cases, source


class HarnessTests(unittest.TestCase):
    def setUp(self):
        self.case = next(c for c in load_cases() if c['id'] == 'argument-negative')
        self.path = Path('fixture.rs')
        self.line = 8

    def diag(self, code='E0277', line=8, message='trait bound not satisfied'):
        return json.dumps({'level':'error','code':{'code':code}, 'message':message,
                           'spans':[{'file_name':'fixture.rs','is_primary':True,'line_start':line,'line_end':line}]})

    def check(self, rc, stderr, control=False):
        return classify(rc, stderr, self.path, self.line, self.case, control)

    def test_manifest_and_rendering(self):
        cases = load_cases()
        self.assertEqual(len(cases), 21)
        for c in cases:
            probe, line = source(c)
            control, cline = source(c, True)
            self.assertEqual(line, cline)
            self.assertEqual(probe.splitlines()[line-1].strip(), c['probe'])
            self.assertEqual(control.splitlines()[line-1].strip(), '// control: no obligation')

    def test_expected_rejection(self): self.assertEqual(self.check(1, self.diag()), 'pass')
    def test_unexpected_acceptance(self): self.assertEqual(self.check(0, ''), 'unexpected_acceptance')
    def test_wrong_code(self): self.assertEqual(self.check(1, self.diag('E0308')), 'wrong_diagnostic')
    def test_wrong_span(self): self.assertEqual(self.check(1, self.diag(line=2)), 'wrong_location')
    def test_unrelated_error(self): self.assertEqual(self.check(1, self.diag()+'\n'+self.diag('E0308')), 'wrong_diagnostic')
    def test_unstructured_error(self): self.assertEqual(self.check(1, 'failure'), 'unclassified_rejection')
    def test_spanless_error(self):
        self.assertEqual(self.check(1, self.diag()+'\n'+json.dumps({'level':'error','message':'unexpected failure','spans':[],'code':None})), 'wrong_diagnostic')
    def test_ice(self): self.assertEqual(self.check(1, 'internal compiler error\n'+self.diag()), 'infrastructure_error')
    def test_signal(self): self.assertEqual(self.check(-9, ''), 'infrastructure_error')
    def test_control_success(self): self.assertEqual(self.check(0, '', True), 'pass')
    def test_control_failure(self): self.assertEqual(self.check(1, self.diag(), True), 'unexpected_rejection')
    def test_summary_ignored(self): self.assertEqual(self.check(1, self.diag()+'\n'+json.dumps({'level':'error','message':'aborting due to 1 previous error','spans':[],'code':None})), 'pass')


if __name__ == '__main__':
    unittest.main()
