"""Real subprocess tests for semantic drift, unsupported facts and failures."""

from __future__ import annotations

from contextlib import contextmanager
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from compatkit.cli import main
from compatkit.runner import run
from compatkit.schema import read_plan

A = "a" * 40
B = "b" * 40

CONSUMER = r'''
import json
import os
import sys
import time

mode = sys.argv[1]
tc = os.environ.get("RUSTUP_TOOLCHAIN")
value = 2 if tc == "tc-b" else 1
if mode == "ok":
    value = 1
elif mode == "both-wrong":
    value = 2
elif mode == "unknown":
    print(json.dumps({"schema_version": 1, "decisions": {},
                      "unsupported": ["value"]}))
    sys.exit(0)
elif mode == "bad":
    print("not valid JSON")
    sys.exit(0)
elif mode == "timeout":
    time.sleep(3)
    sys.exit(0)
elif mode == "failure":
    print("synthetic failing consumer", file=sys.stderr)
    sys.exit(7)
elif mode == "booleq":
    value = 1
elif mode == "noisy":
    print("X" * (1024 * 1024 + 10))
    sys.exit(0)
elif mode == "mutate":
    from pathlib import Path
    Path("pinned-source.txt").write_text("different", encoding="utf-8")
    value = 1
print(json.dumps({"schema_version": 1, "decisions": {"value": value},
                  "unsupported": []}))
'''


class RunnerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        self.bin = self.folder / "bin"
        self.bin.mkdir()
        (self.folder / "consumer.py").write_text(CONSUMER, encoding="utf-8")
        rustc = self.bin / "rustc"
        rustc.write_text(
            "#!" + sys.executable + "\n"
            "import os\n"
            "print('rustc 1.99.0 (fake test-only toolchain)')\n"
            "print('commit-hash: ' + ('b' * 40 if "
            "os.environ.get('RUSTUP_TOOLCHAIN') == 'tc-b' else 'a' * 40))\n",
            encoding="utf-8",
        )
        rustc.chmod(0o755)
        self.env = patch.dict(os.environ, {
            "PATH": str(self.bin) + os.pathsep + os.environ.get("PATH", ""),
        })
        self.env.start()
        self.addCleanup(self.env.stop)
        self.counter = 0

    def plan(self, mode="ok", *, pin=True, expected=1, build=None, timeout=5):
        body = {
            "schema_version": 1,
            "project": "runner-test",
            "variants": [
                {"id": "before", "toolchain": "tc-a"},
                {"id": "after", "toolchain": "tc-b"},
            ],
            "timeout_seconds": timeout,
            "inputs": [{"path": "consumer.py"}],
            "cases": [{
                "id": "decision",
                "argv": [sys.executable, "consumer.py", mode],
                "expected": {"decisions": {"value": expected}},
            }],
        }
        if pin:
            body["variants"][0]["rustc_commit"] = A
            body["variants"][1]["rustc_commit"] = B
        if build is not None:
            body["build"] = build
        p = self.folder / "manifest.json"
        p.write_text(json.dumps(body), encoding="utf-8")
        return read_plan(p)

    def execute(self, mode="ok", **options):
        self.counter += 1
        output = self.folder / ("evidence-" + str(self.counter))
        report = run(self.plan(mode, **options), output)
        self.assertTrue((output / "report.json").is_file())
        self.assertTrue((output / "report.md").is_file())
        return report, output

    def test_real_two_variant_execution_passes_and_preserves_logs(self):
        report, folder = self.execute()
        self.assertEqual(report["status"], "pass")
        self.assertEqual(report["counts"], {"pass": 2})
        self.assertEqual(report["comparisons"][0]["comparison"], "same_observed")
        self.assertEqual(report["warnings"], [])
        self.assertEqual(report["variants"][0]["probe"]["commit"], A)
        log = report["variants"][0]["cases"][0]["execution"]
        self.assertTrue((folder / log["stdout"]).is_file())
        self.assertEqual(len(log["stdout_sha256"]), 64)

    def test_one_variant_semantic_regression(self):
        report, _ = self.execute("regress")
        self.assertEqual(report["counts"]["semantic_regression"], 1)
        self.assertEqual(report["counts"]["pass"], 1)
        self.assertEqual(report["comparisons"][0]["comparison"], "different_observed")
        self.assertEqual(report["variants"][1]["cases"][0]["mismatched_keys"], ["value"])

    def test_two_identical_wrong_decisions_never_count_as_correct(self):
        report, _ = self.execute("both-wrong")
        self.assertEqual(report["counts"], {"semantic_regression": 2})
        self.assertEqual(report["comparisons"][0]["comparison"], "same_observed")
        self.assertEqual(report["status"], "fail")

    def test_missing_semantic_fact_is_coverage_gap(self):
        report, _ = self.execute("unknown")
        self.assertEqual(report["counts"], {"coverage_gap": 2})
        self.assertEqual(report["variants"][0]["cases"][0]["unsupported"], ["value"])
        self.assertEqual(report["comparisons"][0]["comparison"], "inconclusive")

    def test_non_json_consumer_output_is_protocol_failure(self):
        report, _ = self.execute("bad")
        self.assertEqual(report["counts"], {"protocol_error": 2})

    def test_process_failure_not_a_failed_semantic_proof(self):
        report, _ = self.execute("failure")
        self.assertEqual(report["counts"], {"execution_failure": 2})

    def test_timeout_does_not_count_as_semantic_regression(self):
        report, _ = self.execute("timeout", timeout=1)
        self.assertEqual(report["counts"], {"timeout": 2})
        self.assertTrue(report["variants"][0]["cases"][0]["execution"]["timed_out"])

    def test_build_failure_blocks_all_cases(self):
        bad_build = [sys.executable, "-c", "import sys; sys.exit(5)"]
        report, _ = self.execute(build=bad_build)
        self.assertEqual(report["counts"], {"blocked": 2})
        self.assertEqual(report["variants"][0]["cases"][0]["blocked_by"], "build_failure")
        self.assertIsNone(report["variants"][0]["cases"][0]["execution"])

    def test_toolchain_mismatch_blocks_affected_variant(self):
        report_plan = self.plan()
        self.counter += 1
        body = json.loads(report_plan.manifest.read_text())
        body["variants"][1]["rustc_commit"] = "c" * 40
        report_plan.manifest.write_text(json.dumps(body))
        report = run(read_plan(report_plan.manifest), self.folder / f"report-{self.counter}")
        self.assertEqual(report["counts"]["blocked"], 1)
        self.assertEqual(report["variants"][1]["probe"]["status"], "toolchain_mismatch")

    def test_mutable_toolchain_marks_report_unpinned(self):
        report, _ = self.execute(pin=False)
        self.assertTrue(any("unpinned" in x for x in report["warnings"]))

    def test_canonical_types_reject_bool_vs_int(self):
        report, _ = self.execute("booleq", expected=True)
        self.assertEqual(report["counts"], {"semantic_regression": 2})

    def test_unbounded_stdout_rejected_instead_of_truncated_to_success(self):
        report, _ = self.execute("noisy")
        self.assertEqual(report["counts"], {"protocol_error": 2})

    def test_unexpected_mutation_of_declared_source_invalidates_run(self):
        pinned = self.folder / "pinned-source.txt"
        pinned.write_text("original", encoding="utf-8")
        plan = self.plan("mutate")
        body = json.loads(plan.manifest.read_text())
        body["inputs"].append({"path": "pinned-source.txt"})
        plan.manifest.write_text(json.dumps(body), encoding="utf-8")
        report = run(read_plan(plan.manifest), self.folder / "changed-inputs")
        self.assertEqual(report["status"], "fail")
        self.assertEqual(report["variants"][0]["status"], "input_changed")
        self.assertEqual(report["variants"][0]["changed_inputs"], ["pinned-source.txt"])
        self.assertEqual(report["variants"][1]["cases"][0]["blocked_by"], "input_changed")

    def test_wrong_pinned_input_digest_fails_before_execution(self):
        plan = self.plan()
        body = json.loads(plan.manifest.read_text())
        body["inputs"][0]["sha256"] = "0" * 64
        plan.manifest.write_text(json.dumps(body), encoding="utf-8")
        output = self.folder / "invalid-input-hash"
        from compatkit.schema import ContractError
        with self.assertRaises(ContractError):
            run(read_plan(plan.manifest), output)
        self.assertFalse(output.exists())

    def test_output_path_must_be_fresh(self):
        plan = self.plan()
        folder = self.folder / "reused"
        self.assertEqual(run(plan, folder)["status"], "pass")
        with self.assertRaises(FileExistsError):
            run(plan, folder)

    def test_cli_fails_closed_for_invalid_manifest(self):
        bad = self.folder / "invalid.json"
        bad.write_text('{"schema_version": 2}', encoding="utf-8")
        code = main(["check", str(bad), "--out", str(self.folder / "bad-output")])
        self.assertEqual(code, 2)
        self.assertFalse((self.folder / "bad-output").exists())


if __name__ == "__main__":
    unittest.main()
