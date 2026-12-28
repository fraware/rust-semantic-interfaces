"""Local controls for the upgrade screen and source replay. No network."""
from pathlib import Path
import tempfile
import unittest

from first_transition import channel, git, inspect_pin, screen
from transfer_5344 import apply, blob, patch, setup, TARGET, verify_edits


class ScreenTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name) / "kani"
        setup(self.repo, {"rust-toolchain.toml": self.pin("nightly-A")})
        self.anchor = self.head()
        self.baseline = inspect_pin(self.repo, self.anchor)["blob"]

    @staticmethod
    def pin(value):
        return f'[toolchain]\nchannel = "{value}"\n'.encode()

    def head(self):
        return git(self.repo, "rev-parse", "HEAD").decode().strip()

    def advance(self, value):
        path = self.repo / "rust-toolchain.toml"
        if value is None:
            path.unlink()
        else:
            path.write_bytes(self.pin(value))
        git(self.repo, "-c", "user.name=Test", "-c", "user.email=t@example.invalid",
            "commit", "-qam", "step", "--allow-empty")
        return self.head()

    def run_screen(self, **kwargs):
        return screen(self.repo, self.head(), anchor=kwargs.get("anchor", self.anchor),
                      baseline=kwargs.get("baseline", self.baseline))

    def test_empty(self):
        self.assertEqual(self.run_screen()["ledger"], [])
        self.assertIsNone(self.run_screen()["selected"])

    def test_first_even_if_reverted(self):
        parent = self.advance("nightly-A")
        first = self.advance("nightly-B")
        self.advance("nightly-A")
        self.advance("stable")
        result = self.run_screen()
        self.assertEqual(result["selected"], [parent, first])
        self.assertEqual(len(result["ledger"]), 2)

    def test_missing_pin_interrupts(self):
        self.advance(None)
        self.advance("beta")
        with self.assertRaises(ValueError):
            self.run_screen()

    def test_malformed(self):
        for bad in (b"", b"toolchain=1", b"[toolchain]\nchannel=5", self.pin(" "),
                    b"[toolchain]\nchannel="):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                channel(bad)

    def test_secondary_parent_excluded(self):
        git(self.repo, "checkout", "-qb", "side")
        side = self.advance("beta")
        git(self.repo, "checkout", "-q", "--detach", self.anchor)
        parent = self.advance("nightly-A")
        git(self.repo, "-c", "user.name=Test", "-c", "user.email=t@example.invalid",
            "merge", "-q", "--no-ff", "-m", "merge", side)
        self.assertEqual(self.run_screen()["selected"], [parent, self.head()])
        with self.assertRaises(ValueError):
            self.run_screen(anchor=side, baseline=inspect_pin(self.repo, side)["blob"])

    def test_wrong_anchor_blob(self):
        with self.assertRaises(ValueError):
            self.run_screen(baseline="0"*40)

    def test_reversed_history(self):
        later = self.advance("nightly-A")
        git(self.repo, "checkout", "-q", "--detach", self.anchor)
        with self.assertRaises(ValueError):
            self.run_screen(anchor=later)

    def test_shallow_history(self):
        shallow = self.repo.parent / "shallow"
        git(self.repo, "clone", "-q", "--depth=1", self.repo.as_uri(), str(shallow))
        with self.assertRaises(ValueError):
            screen(shallow, self.anchor, anchor=self.anchor, baseline=self.baseline)


class ReplayTests(unittest.TestCase):
    def test_blob(self):
        self.assertEqual(blob(b""), "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")

    def test_conflict(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "fixture"
            setup(root, {TARGET: b"conflicting\n"})
            with self.assertRaises(RuntimeError):
                apply(root, patch(b"original\n", b"migration\n"))

    def test_edit_controls(self):
        old = (b"rustc_session::config::OutputType\n= *const_op.const_.ty().kind()\n"
               b"match *ty.kind() {\n=> Some(*inner),\n" + b"x\n"*6 + b"body.required_consts()\n")
        new = old.replace(b"config", b"output").replace(b"*", b"")
        m = old.replace(b"body.", b"owner.")
        n = new.replace(b"body.", b"owner.")
        verify_edits(old, new, m, n)
        for args in ((old, new, m, n+b"extra"), (old, new, old, new),
                     (old+old, new+new, m, n), (old, new, m, m)):
            with self.subTest(), self.assertRaises(ValueError):
                verify_edits(*args)


if __name__ == "__main__":
    unittest.main()
