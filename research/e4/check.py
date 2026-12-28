"""Pinned E4 source/codegen and public MIR projection experiment."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
PIN = "a27f10be2667d9e20097e243fd5e9c25c6b5c7fe"
# Independently compile each call at metadata/object stages. Do not alter expectations after execution.
CASES = [
    ("clean", "clean::<2>();", True, None),
    ("direct-positive", "direct::<4>();", True, None),
    ("direct-negative", "direct::<2>();", False, "E4 direct requires N >= 4"),
    ("hidden-positive", "hidden::<4>();", True, None),
    ("hidden-negative", "hidden::<2>();", False, "E4 hidden requires N >= 4"),
    ("wrapper-positive", "wrapper::<4>();", True, None),
    ("wrapper-negative", "wrapper::<2>();", False, "E4 direct requires N >= 4"),
    ("type-positive", "type_guard::<u32>();", True, None),
    ("type-negative", "type_guard::<u8>();", False, "E4 type requires size >= 4"),
]
NAMES = {"clean", "direct", "hidden", "wrapper", "type_guard"}


def invoke(args):
    try:
        p = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
        return {"returncode": p.returncode, "stdout": p.stdout, "stderr": p.stderr}
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"returncode": None, "stdout": "", "stderr": str(exc)}


def span_matches(span, filename, line):
    while isinstance(span, dict):
        if Path(span.get("file_name", "")).name == filename and span.get("line_start", 0) <= line <= span.get("line_end", -1):
            return True
        expansion = span.get("expansion")
        span = expansion.get("span") if isinstance(expansion, dict) else None
    return False


def rejected(record, message, filename, line):
    if record["returncode"] != 1 or "internal compiler error" in record["stderr"].lower():
        return False
    errors = []
    for raw in record["stderr"].splitlines():
        try:
            d = json.loads(raw)
        except json.JSONDecodeError:
            return False
        if d.get("level") != "error":
            continue
        if not d.get("spans") and d.get("message", "").startswith("aborting due to "):
            continue
        errors.append(d)
    return bool(errors) and all(
        (e.get("code") or {}).get("code") == "E0080" and message in json.dumps(e)
        and any(s.get("is_primary") and span_matches(s, filename, line) for s in e.get("spans", []))
        for e in errors
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rustc", required=True)
    parser.add_argument("--driver", required=True, type=Path)
    parser.add_argument("--sysroot", required=True)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    report = {"status": "blocked", "compiler": invoke([args.rustc, "-vV"]), "cases": []}

    def save():
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    if report["compiler"]["returncode"] != 0 or f"commit-hash: {PIN}" not in report["compiler"]["stdout"].splitlines():
        report["blocker"] = "compiler pin mismatch"
        save()
        return 2
    fixture = (ROOT / "fixture.rs").read_text(encoding="utf-8")
    report["fixture_sha256"] = hashlib.sha256(fixture.encode()).hexdigest()
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        control = work / "control.rs"
        control.write_text(fixture, encoding="utf-8")

        def compile_source(path, stage, opt):
            return invoke([args.rustc, "--edition=2021", "--crate-type=lib", "--crate-name=e4_probe",
                           "-Zmir-opt-level=3", f"-Copt-level={opt}", f"--emit={stage}",
                           "--error-format=json", "-o", str(work / "out"), str(path)])

        report["controls"] = {f"{stage}-O{opt}": compile_source(control, stage, opt)
                              for stage, opt in [("metadata", 0), ("obj", 0), ("obj", 3)]}
        if not all(r["returncode"] == 0 for r in report["controls"].values()):
            report["blocker"] = "shared control failed"
            save()
            return 2
        driver = invoke([str(args.driver.resolve()), str(control), args.sysroot])
        report["driver"] = driver
        rows = {}
        parse_errors = []
        for line in driver["stdout"].splitlines():
            if not line.startswith("E4\t"):
                continue
            try:
                _, name, *counts = line.split("\t")
                vals = list(map(int, counts))
                if name not in NAMES or name in rows or len(vals) != 6 or min(vals) < 0:
                    raise ValueError("invalid or duplicate driver row")
                row = dict(zip(("required", "traversed", "unevaluated", "missing", "nonempty_args", "distinct_spans"), vals))
                if not (row["missing"] <= row["unevaluated"] <= row["required"]
                        and row["nonempty_args"] <= row["unevaluated"]
                        and row["distinct_spans"] <= row["required"]):
                    raise ValueError("inconsistent counts")
                rows[name] = row
            except ValueError as exc:
                parse_errors.append(str(exc))
        report["projection"] = rows
        report["parse_errors"] = parse_errors
        for name, call, expect_obj, msg in CASES:
            source = fixture + "pub fn probe() { " + call + " }\n"
            path = work / (name + ".rs")
            path.write_text(source, encoding="utf-8")
            raw = {f"{stage}-O{opt}": compile_source(path, stage, opt)
                   for stage, opt in [("metadata", 0), ("obj", 0), ("obj", 3)]}
            if msg:
                line = next(i for i, s in enumerate(fixture.splitlines(), 1) if msg in s)
            else:
                line = 0
            ok = raw["metadata-O0"]["returncode"] == 0 and all(
                raw[k]["returncode"] == 0 if expect_obj else rejected(raw[k], msg, path.name, line)
                for k in ("obj-O0", "obj-O3"))
            report["cases"].append({"id": name, "expected_object_accept": expect_obj, "expected_message": msg,
                                    "source_sha256": hashlib.sha256(source.encode()).hexdigest(), "raw": raw, "pass": ok})
    # Preconditions for the key witness. Counts intentionally not fixed beyond the necessary claims.
    conditions = {
        "complete_projection": driver["returncode"] == 0 and not parse_errors and set(rows) == NAMES,
        "clean_has_no_required_consts": rows.get("clean", {}).get("required") == 0,
        "wrapper_has_no_local_required_consts": rows.get("wrapper", {}).get("required") == 0,
        "guards_preserve_unevaluated_identity_and_arguments": all(
            rows.get(n, {}).get("unevaluated", 0) > 0 and rows.get(n, {}).get("nonempty_args", 0) > 0
            for n in ("direct", "hidden", "type_guard")),
        "optimized_away_obligation_missing_from_traversal": rows.get("hidden", {}).get("missing", 0) > 0,
    }
    report["conditions"] = conditions
    passed = sum(c["pass"] for c in report["cases"])
    ok = all(conditions.values()) and passed == len(CASES)
    report["status"] = "pass" if ok else "fail"
    save()
    print(f"E4: {passed}/{len(CASES)} source cases matched; conditions={conditions}")
    for name, row in rows.items():
        print(name, row)
    for c in report["cases"]:
        print(c["id"], c["pass"], {k: v["returncode"] for k, v in c["raw"].items()})
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
