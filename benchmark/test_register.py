"""Keep reproduction claims aligned with archived evidence."""
import json
from pathlib import Path
import re
import unittest
from reproduce import GROUPS

ROOT = Path(__file__).parent


class RegistryTests(unittest.TestCase):
    def test_inventory(self):
        register = (ROOT / "REGISTER.md").read_text()
        local, upstream = register.split("## Second cohort")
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

    def test_second_cohort(self):
        data = json.loads((ROOT / "register-baseline.json").read_text())
        rows = (ROOT / "REGISTER.md").read_text().split("## Second cohort")[1]
        self.assertEqual(set(re.findall(r"^\| \[(\d+)\]", rows, re.M)), set(data))
        self.assertEqual(sum(map(len, data.values())), 48)
        for issue, samples in data.items():
            with self.subTest(issue=issue):
                decisions = []
                versions = next(group[int(issue)] for group in GROUPS.values() if int(issue) in group)
                labels = [f"1.{v}" if isinstance(v, int) else v for v in versions]
                line, = [l for l in rows.splitlines() if l.startswith(f"| [{issue}]")]
                self.assertEqual(line.split("|")[3].strip(), " → ".join(labels[-3:]))
                for version in versions:
                    sample = samples[f"1.{version}.0" if isinstance(version, int) else version]
                    self.assertRegex(sample["compiler"], r"^[0-9a-f]{40}$")
                    obs = sample["observation"]
                    if issue == "136777":
                        decisions.append(obs["links"][1] == ["macro.second.html", "second"])
                    elif issue == "149786":
                        decisions.append(obs["width"])
                    else:
                        decisions.append(obs["exit"] == 0)
                self.assertEqual(decisions, [decisions[0]] * (len(samples) - 2)
                                 + [not decisions[0], decisions[0]])
