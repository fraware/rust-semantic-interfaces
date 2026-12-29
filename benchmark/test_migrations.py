"""Adjudicate new behavioral failures separately from build and inherited failures."""
from copy import deepcopy
from pathlib import Path
import tempfile
import tomllib
import unittest

from migrations import classify, materialize, TESTS


class MigrationTests(unittest.TestCase):
    def test_primary(self):
        before = {"project": "demo", "version": "old"}
        for k in ("check", "clippy", "test"):
            before[k] = {"exit": 0, "errors": [], "warnings": 0}
        after = deepcopy(before)
        after["version"] = "new"
        after["test"]["exit"] = 101
        self.assertTrue(classify(before, after)["primary"])
        for k, field, value in [("check", "exit", 101), ("test", "errors", ["E0310"]),
                                ("clippy", "warnings", 1), ("clippy", "exit", 101)]:
            changed = deepcopy(after)
            changed[k][field] = value
            self.assertFalse(classify(before, changed)["primary"])
        self.assertFalse(classify(after, after)["primary"])

    def test_graph(self):
        for name in TESTS:
            with tempfile.TemporaryDirectory() as work:
                root = Path(work)
                materialize(root, name)
                packages = tomllib.loads((root / "Cargo.lock").read_text())["package"]
                names = {p["name"] for p in packages}
                self.assertIn(name, names)
                for package in packages:
                    self.assertLessEqual(set(package.get("dependencies", [])), names)
                    if package["name"] != "client":
                        self.assertRegex(package["checksum"], r"^[0-9a-f]{64}$")
