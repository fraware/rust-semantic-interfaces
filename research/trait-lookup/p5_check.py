"""Fail-closed analysis of actual call-site reachability and fault sensitivity.

A passing proof alone is not exposure evidence. Positive probe traces and
deliberate perturbations are independent endpoints.
"""
import json
from pathlib import Path
import sys
from p5_run import PROBE_CASES, FAULT_CASES, MARKERS


def inspect(reports: dict) -> dict:
    if set(reports) != {"probe", "fault_stable", "fault_legacy"}:
        raise ValueError("missing registered experimental arms")
    seen = {}
    for mode, r in reports.items():
        if r.get("mode") != mode:
            raise ValueError(f"misidentified arm {mode}")
        rows = r.get("cases", [])
        expected = PROBE_CASES if mode == "probe" else FAULT_CASES
        if len(rows) != len(expected) or tuple(v["label"] for v in rows) != expected:
            raise ValueError(f"{mode}: selected tasks or ordering changed")
        if len({v["source_blob"] for v in rows if v["source_blob"]}) == 0:
            raise ValueError("source provenance missing")
        seen[mode] = {}
        for case in rows:
            name = case["label"]
            if mode == "probe":
                if case["exit"] != 0 or case["proof"] != "SUCCESSFUL":
                    raise ValueError(f"{name}: observed proof not successful")
                if case["poisons"]:
                    raise ValueError("poison signature in probe build")
                sites = {
                    "stable": sum("P5_CALL" in t and "stable" in t for t in case["trace"]),
                    "legacy": sum("P5_CALL" in t and "legacy" in t for t in case["trace"]),
                }
                seen[mode][name] = sites
            else:
                marker = MARKERS[mode]
                if case["exit"] == 0 or marker not in case["poisons"]:
                    raise ValueError(f"{mode} / {name}: injection did not reach code")
                if case["proof"] is not None:
                    raise ValueError("fault outcome misclassified as completed proof")
                seen[mode][name] = marker
    totals = {
        site: sum(r[site] for r in seen["probe"].values())
        for site in ("stable", "legacy")
    }
    if totals["stable"] == 0 or totals["legacy"] == 0:
        raise ValueError(
            f"selected real tests did not expose both changed lookup sites: {totals}"
        )
    binaries = {
        mode: r["compiler_binary_sha256"] for mode, r in reports.items()
    }
    if len(set(binaries.values())) != 3:
        raise ValueError("experimental binaries not distinguishable")
    return {
        "trace_totals": totals,
        "per_test_trace_counts": seen["probe"],
        "faults_observed": {
            mode: list(seen[mode]) for mode in ("fault_stable", "fault_legacy")
        },
        "binaries": binaries,
        "scope": "runtime causal exposure on selected pinned real Kani and CBMC harnesses",
    }


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: p5_check.py EVIDENCE_DIRECTORY")
    directory = Path(sys.argv[1])
    reports = {
        name: json.loads((directory / name / "results.json").read_text())
        for name in ("probe", "fault_stable", "fault_legacy")
    }
    result = inspect(reports)
    (directory / "report.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print("P5_CAUSAL_RESULT", json.dumps(result, sort_keys=True))
