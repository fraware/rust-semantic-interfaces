"""Keep reproduction claims aligned with archived evidence."""
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).parent


class RegistryTests(unittest.TestCase):
    def test_inventory(self):
        register = (ROOT / "REGISTER.md").read_text()
        local, upstream = register.split("## Upstream evidence awaiting local reproduction")
        links = re.findall(r"^\| \[\d+\]\((https://github.com/rust-lang/[^)]+)\)", register, re.M)
        self.assertEqual(len(links), 25)
        self.assertEqual(len(set(links)), 25)
        self.assertEqual(len(re.findall(r"/commit/[0-9a-f]{40}\)", upstream)), 15)
        self.assertEqual(local.count("/issues/"), 10)

    def test_clippy_transitions(self):
        data = json.loads((ROOT / "lints.json").read_text())
        register = (ROOT / "REGISTER.md").read_text()
        releases = [v.removesuffix(".0") for v in data["commits"]]
        for case in data["cases"].values():
            with self.subTest(issue=case["issue"]):
                rows = [line for line in register.splitlines() if case["issue"] + ")" in line]
                if not re.search("qw+q", case["pattern"]):
                    self.assertFalse(rows)
                    continue
                row, = rows
                dates = row.split("|")[3:6]
                indices = [releases.index(v.strip()) for v in dates]
                self.assertEqual(sorted(indices), indices)
                self.assertEqual("".join(case["pattern"][i] for i in indices), "qwq")
