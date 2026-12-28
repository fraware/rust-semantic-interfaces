from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

from compatkit.repository import decide, proposals, warnings


class Controls(unittest.TestCase):
    def setUp(self):
        with ZipFile("evidence/p20/binding-17517744712.zip") as z:
            self.messages = z.read("original-before.out").decode()
            self.old = z.read("original-before.mir").decode()
            self.new = z.read("original-after.mir").decode()

    def test_policies(self):
        for method in ("try_lock_shared", "unlock"):
            for policy in ("review", "migrate"):
                result, patches = decide(Path("."), self.messages, self.old, self.new, method, policy)
                self.assertEqual(result["observation"], "target_difference")
                self.assertFalse(patches)
            result, patches = decide(Path("."), self.messages, self.old, self.old, method, "preserve")
            self.assertEqual(result["decision"], "no_edit")
            self.assertFalse(patches)

    def test_missing(self):
        for messages, old in (("", self.old), (self.messages, ""), (self.messages, self.old * 2)):
            result, patches = decide(Path("."), messages, old, self.new, "unlock", "preserve")
            self.assertFalse(patches)
            self.assertEqual(result["decision"], "review")

    def test_syntax(self):
        source = b"""fn f<T>(x:T) {
    x.frob::<Vec<u8>>(a, g(b, c));
    check!(state.file.frob(a), expected);
    mod1::make::<T>().frob();
}
macro_rules! example { ($v:expr) => { assert_eq!($v.frob(&3), true) } }
"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"lib.rs").write_bytes(source)
            sites = {("lib.rs", i, i+4): "ext::Trait::frob" for i in range(len(source))
                     if source[i:i+4] == b"frob"}
            patch = dict(proposals(root, sites, "frob"))["shared"]
            for arg in ("::<Vec<u8>>(&x, a, g(b, c))", "(&state.file, a)",
                        "(&(mod1::make::<T>()))", "(&($v), &3)"):
                self.assertIn("ext::Trait::frob"+arg, patch)
            with self.assertRaises(ValueError):
                list(proposals(root, {("../lib.rs", 0, 4): "T::frob"}, "frob"))

    def test_repeated_diagnostic(self):
        self.assertEqual(len(warnings(self.messages.rstrip()+"\n"+self.messages, "unlock")), 1)
