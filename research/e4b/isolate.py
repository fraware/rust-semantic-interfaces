"""E4b: isolate unexpected acceptance; retain the failed E4 experiment unchanged."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

PIN = "a27f10be2667d9e20097e243fd5e9c25c6b5c7fe"
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "e4"))
from check import CASES, rejected, invoke

# Independent factors: compiler MIR optimization and how a probe is made
# reachable. The noinline variant adds a further explicit intervention.
MODES = ("default", "mir0", "mir3")
ROOTS = ("original", "exported", "exported_noinline")


def main():
    rustc, output = sys.argv[1:]
    report = {"compiler": invoke([rustc, "-vV"]), "observations": [], "controls": []}
    def save():
        Path(output).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if report["compiler"]["returncode"] != 0 or f"commit-hash: {PIN}" not in report["compiler"]["stdout"].splitlines():
        report["status"] = "blocked"
        save()
        return 2
    original = (ROOT / "e4/fixture.rs").read_text(encoding="utf-8")
    report["original_fixture_sha256"] = hashlib.sha256(original.encode()).hexdigest()
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        for mode in MODES:
            mir_flags = [] if mode == "default" else ["-Zmir-opt-level=" + mode[-1]]
            for root in ROOTS:
                fixture = original if root != "exported_noinline" else original.replace("pub fn ", "#[inline(never)]\npub fn ")
                prefix = "pub fn probe() { " if root == "original" else '#[no_mangle] pub extern "C" fn probe() { '
                for opt in (0, 3):
                    def compile_text(text):
                        path = work / "probe.rs"
                        path.write_text(text, encoding="utf-8")
                        out = work / "probe.o"
                        out.unlink(missing_ok=True)
                        args = [rustc, "--edition=2021", "--crate-type=lib", "--crate-name=e4b_probe",
                                *mir_flags, f"-Copt-level={opt}", "--emit=obj", "--error-format=json",
                                "-o", str(out), str(path)]
                        record = invoke(args)
                        record["output_exists"] = out.is_file()
                        if out.is_file():
                            record["object_sha256"] = hashlib.sha256(out.read_bytes()).hexdigest()
                            record["object_bytes"] = out.stat().st_size
                        return record
                    label = {"mode": mode, "root": root, "opt": opt}
                    control = compile_text(fixture)
                    report["controls"].append({**label, "raw": control})
                    if control["returncode"] != 0 or not control["output_exists"]:
                        continue
                    for name, call, expected_obj, msg in CASES:
                        source = fixture + prefix + call + " }\n"
                        raw = compile_text(source)
                        if raw["returncode"] == 0 and raw["output_exists"]:
                            status = "accepted"
                        elif msg:
                            line = next(i for i, s in enumerate(fixture.splitlines(), 1) if msg in s)
                            status = "expected_E0080" if rejected(raw, msg, "probe.rs", line) else "other_failure"
                        else:
                            status = "other_failure"
                        report["observations"].append({**label, "case": name, "source_sha256": hashlib.sha256(source.encode()).hexdigest(),
                                                       "expected_positive": expected_obj, "status": status, "raw": raw})
    rows = report["observations"]
    expected_rows = len(MODES)*len(ROOTS)*2*len(CASES)
    report["conditions"] = {
        "complete": len(rows) == expected_rows,
        "all_positive_controls_accepted": all(r["status"] == "accepted" for r in rows if r["expected_positive"]),
        "no_unclassified_failures": all(r["status"] != "other_failure" for r in rows),
    }
    # This experiment measures a sensitivity surface, not a prespecified universal
    # rejection claim. Unexpected acceptance of negative probes stays visible.
    report["status"] = "complete" if all(report["conditions"].values()) else "incomplete"
    save()
    print(f"E4b observations={len(rows)}/{expected_rows}; conditions={report['conditions']}")
    for mode in MODES:
        for root in ROOTS:
            for opt in (0,3):
                selected = [r for r in rows if r["mode"] == mode and r["root"] == root and r["opt"] == opt and not r["expected_positive"]]
                print(mode, root, opt, {r["case"]: r["status"] for r in selected})
    return 0 if report["status"] == "complete" else 1


if __name__ == "__main__":
    sys.exit(main())
