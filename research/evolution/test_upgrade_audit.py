"""Negative controls for a narrow, source-level upgrade study."""
import unittest
from upgrade_audit import function_slice, patch_changes, object_hash, ANCHOR

class Tests(unittest.TestCase):
    def setUp(self):
        self.func=ANCHOR+"\n x: u32,\n) -> bool {\n let a = body.required_consts().iter().any(|_| { true });\n if a { true } else { false }\n}\n"
    def test_exact_slice(self):
        self.assertEqual(function_slice("before\n"+self.func),self.func.strip())
    def test_ambiguous(self):
        with self.assertRaises(ValueError):
            function_slice(self.func+self.func)
    def test_unclosed(self):
        with self.assertRaises(ValueError):
            function_slice(self.func[:-2])
    def test_patch(self):
        self.assertEqual(patch_changes("@@ -1 +1 @@\n-old\n+new\n ctx"),(["old"],["new"]))
    def test_changed_extraction_detected(self):
        before,after=patch_changes("@@ -1 +1 @@\n- body.required_consts()\n+ body.cache()\n")
        self.assertTrue(any("required_consts" in x for x in before+after))
    def test_git_hash(self):
        self.assertEqual(object_hash(b"hello\n"),"ce013625030ba8dba906f756967f9e9ca394464a")

if __name__=="__main__":
    unittest.main()
