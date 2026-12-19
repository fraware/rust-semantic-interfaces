"""Independent failure controls for the P5 reachability/perturbation assessor."""
from copy import deepcopy
import unittest
from p5_run import PROBE_CASES, FAULT_CASES, MARKERS
from p5_check import inspect


def sample():
    obj = {}
    for mode in ("probe", "fault_stable", "fault_legacy"):
        chosen = PROBE_CASES if mode == "probe" else FAULT_CASES
        obj[mode] = {
            "mode": mode,
            "compiler_binary_sha256": f"binary-{mode}",
            "cases": [{
                "label": label,
                "source_blob": "blob",
                "exit": 0 if mode == "probe" else 101,
                "proof": "SUCCESSFUL" if mode == "probe" else None,
                "trace": ["P5_CALL\tstable\tbar", "P5_CALL\tlegacy\tbar"] if mode == "probe" else [],
                "poisons": [] if mode == "probe" else [MARKERS[mode]],
            } for label in chosen],
        }
    return obj


class CausalControls(unittest.TestCase):
    def test_matched_probes_and_faults(self):
        r = inspect(sample())
        self.assertEqual(len(r["faults_observed"]["fault_stable"]), len(FAULT_CASES))

    def test_no_stable_site_exposure(self):
        obj = sample()
        for row in obj["probe"]["cases"]:
            row["trace"] = ["P5_CALL\tlegacy\tbar"]
        with self.assertRaises(ValueError):
            inspect(obj)

    def test_no_legacy_site_exposure(self):
        obj = sample()
        for row in obj["probe"]["cases"]:
            row["trace"] = ["P5_CALL\tstable\tbar"]
        with self.assertRaises(ValueError):
            inspect(obj)

    def test_fault_silent(self):
        obj = sample()
        obj["fault_stable"]["cases"][0]["poisons"] = []
        with self.assertRaises(ValueError):
            inspect(obj)

    def test_fault_not_hit(self):
        obj = sample()
        obj["fault_legacy"]["cases"][0]["exit"] = 0
        with self.assertRaises(ValueError):
            inspect(obj)

    def test_missing_case(self):
        obj = sample()
        obj["probe"]["cases"].pop()
        with self.assertRaises(ValueError):
            inspect(obj)

    def test_mislabeled_arm(self):
        obj = sample()
        obj["fault_stable"]["mode"] = "fault_legacy"
        with self.assertRaises(ValueError):
            inspect(obj)

    def test_identical_binaries(self):
        obj = sample()
        obj["fault_stable"]["compiler_binary_sha256"] = obj["probe"]["compiler_binary_sha256"]
        with self.assertRaises(ValueError):
            inspect(obj)

    def test_proof_failed(self):
        obj = sample()
        obj["probe"]["cases"][0]["proof"] = "FAILED"
        with self.assertRaises(ValueError):
            inspect(obj)

    def test_unexpected_poison(self):
        obj = sample()
        obj["probe"]["cases"][0]["poisons"] = [MARKERS["fault_stable"]]
        with self.assertRaises(ValueError):
            inspect(obj)


if __name__ == "__main__":
    unittest.main()
