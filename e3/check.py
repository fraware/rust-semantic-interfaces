"""E3: compare parent-clause projection, metadata and code generation on pinned rustc."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
PIN = "a27f10be2667d9e20097e243fd5e9c25c6b5c7fe"
# (probe declaration, expected metadata, expected object, own clauses, all clauses, diagnostic code)
CASES = {
    "parent-positive": ("pub fn probe() { Wrapper::<Good>::inherited(); }", True, True, True, True, None),
    "parent-negative": ("pub fn probe() { Wrapper::<Bad>::inherited(); }", False, False, True, False, "E0599"),
    "const-bound-positive": ("pub fn probe() { const_bound::<Good, 3>(); }", True, True, True, True, None),
    "const-bound-negative": ("pub fn probe() { const_bound::<Good, 4>(); }", False, False, False, False, "E0277"),
    "guard-positive": ("pub fn probe() { guard::<4>(); }", True, True, True, True, None),
    "guard-negative": ("pub fn probe() { guard::<2>(); }", True, False, True, True, "E0080"),
    "static-owned": ("pub fn probe() { static_bound::<Good>(); }", True, True, True, True, None),
    "static-reference": ("pub fn probe() { static_bound::<&'static u32>(); }", True, True, True, True, None),
    # Contextual lifetimes deliberately excluded from the ground driver.
    "contextual-static-positive": ("pub fn probe<'a: 'static>() { static_bound::<&'a u32>(); }", True, None, None, None, None),
    "contextual-static-negative": ("pub fn probe<'a>() { static_bound::<&'a u32>(); }", False, None, None, None, "lifetime"),
}


def invoke(args):
    try:
        p = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
        return {"returncode": p.returncode, "stdout": p.stdout, "stderr": p.stderr}
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"returncode": None, "stdout": "", "stderr": str(exc)}


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def span_matches(span, filename, target_line, follow_expansion=False):
    """Match primary location or, for E0080, its macro invocation chain.
    
    Do not match macro definition sites, arbitrary secondary spans or notes.
    """
    while isinstance(span, dict):
        if (Path(span.get("file_name", "")).name == filename
                and span.get("line_start", 0) <= target_line <= span.get("line_end", -1)):
            return True
        if not follow_expansion:
            break
        expansion = span.get("expansion")
        span = expansion.get("span") if isinstance(expansion, dict) else None
    return False


def matches(record, expected, code, filename, target_line):
    if expected:
        return record["returncode"] == 0 and "internal compiler error" not in record["stderr"].lower()
    if record["returncode"] != 1 or "internal compiler error" in record["stderr"].lower():
        return False
    errors = []
    for line in record["stderr"].splitlines():
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            return False
        if d.get("level") != "error":
            continue
        if not d.get("spans") and d.get("message", "").startswith("aborting due to "):
            continue
        errors.append(d)
    if not errors:
        return False
    for e in errors:
        if code == "lifetime":
            if "lifetime" not in e.get("message", "").lower():
                return False
        elif (e.get("code") or {}).get("code") != code:
            return False
        if code == "E0080" and "E3 guard requires N >= 4" not in json.dumps(e):
            return False
        if not any(s.get("is_primary") and span_matches(s, filename, target_line, code == "E0080")
                   for s in e.get("spans", [])):
            return False
    return True


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rustc", required=True)
    p.add_argument("--driver", required=True, type=Path)
    p.add_argument("--sysroot", required=True)
    p.add_argument("--out", required=True, type=Path)
    args = p.parse_args()
    report = {"status": "blocked", "cases": [], "compiler": invoke([args.rustc, "-vV"])}
    def save():
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2) + "\n")
    if report["compiler"]["returncode"] != 0 or f"commit-hash: {PIN}" not in report["compiler"]["stdout"].splitlines():
        report["blocker"] = "compiler pin mismatch"
        save()
        return 2
    fixture = (ROOT / "fixture.rs").read_text(encoding="utf-8")
    report["fixture_sha256"] = sha(fixture)
    guard_line = next(i for i, line in enumerate(fixture.splitlines(), 1) if "E3 guard requires" in line)
    probe_line = len(fixture.splitlines()) + 1
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        control = work / "control.rs"
        control.write_text(fixture)
        def compile_source(path, stage):
            return invoke([args.rustc, "--edition=2021", "--crate-type=lib", "--crate-name=e3_probe",
                f"--emit={stage}", "--error-format=json", "-o", str(work / ("out." + stage)), str(path)])
        report["controls"] = {s: compile_source(control, s) for s in ("metadata", "obj")}
        if not all(matches(r, True, None, control.name, 0) for r in report["controls"].values()):
            report["blocker"] = "control failed"
            save()
            return 2
        report["driver"] = invoke([str(args.driver.resolve()), str(control), args.sysroot])
        rows = {}
        parse_errors = []
        for line in report["driver"]["stdout"].splitlines():
            if not line.startswith("E3\t"):
                continue
            try:
                _, ident, own, full, own_n, all_n, required_n = line.split("\t")
                if ident in rows or ident not in CASES or CASES[ident][3] is None or own not in ("true", "false") or full not in ("true", "false"):
                    raise ValueError("invalid or duplicate driver row")
                counts = tuple(map(int, (own_n, all_n, required_n)))
                if min(counts) < 0:
                    raise ValueError("negative count")
                rows[ident] = {"own": own == "true", "all": full == "true",
                               "own_n": counts[0], "all_n": counts[1], "required_n": counts[2]}
            except ValueError as exc:
                parse_errors.append(str(exc))
        report["driver_parse_errors"] = parse_errors
        for ident, (probe, meta, obj, own, full, code) in CASES.items():
            source = fixture + probe + "\n"
            path = work / (ident + ".rs")
            path.write_text(source)
            raw = {"metadata": compile_source(path, "metadata")}
            if obj is not None:
                raw["obj"] = compile_source(path, "obj")
            source_ok = matches(raw["metadata"], meta, code, path.name, probe_line)
            if obj is not None:
                source_ok = source_ok and matches(raw["obj"], obj, code, path.name,
                    guard_line if code == "E0080" else probe_line)
            observed = rows.get(ident)
            driver_ok = own is None and observed is None or (
                observed is not None and observed["own"] == own and observed["all"] == full
                and observed["all_n"] >= observed["own_n"]
                and (not ident.startswith("parent-") or observed["all_n"] > observed["own_n"])
                and (not ident.startswith("guard-") or observed["required_n"] > 0))
            report["cases"].append({"id": ident, "source_sha256": sha(source),
                "expected": {"metadata": meta, "obj": obj, "own": own, "all": full, "code": code},
                "source": raw, "observed_driver": observed,
                "source_matches": source_ok, "driver_matches": driver_ok, "pass": source_ok and driver_ok})
    passed = sum(c["pass"] for c in report["cases"])
    ok = report["driver"]["returncode"] == 0 and not parse_errors and len(rows) == 8 and passed == len(CASES)
    report["status"] = "pass" if ok else "fail"
    save()
    print(f"E3: {passed}/{len(CASES)} cases matched; driver rows={len(rows)}")
    for c in report["cases"]:
        print(c["id"], c["pass"], c["observed_driver"], {k:v["returncode"] for k,v in c["source"].items()})
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
