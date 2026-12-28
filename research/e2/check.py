"""Compare read-only internal predicate results with isolated source observations."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
# Expectations fixed before execution: source acceptance, trait-only, full predicates.
CASES = {
    "copy-positive": ("copy_bound::<Good>();", True, True, True, None),
    "copy-negative": ("copy_bound::<Bad>();", False, False, False, "E0277"),
    "relation-positive": ("relation_bound::<Left, u32>();", True, True, True, None),
    "relation-negative": ("relation_bound::<Left, u64>();", False, False, False, "E0277"),
    "assoc-positive": ("assoc_bound::<Left, u32>();", True, True, True, None),
    "assoc-negative": ("assoc_bound::<Left, u64>();", False, True, False, "E0271"),
}
PIN = "a27f10be2667d9e20097e243fd5e9c25c6b5c7fe"


def invoke(args):
    proc = subprocess.run(args, capture_output=True, text=True, timeout=60)
    return {"returncode": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr}


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def expected_rejection(record, line, code, filename):
    if record["returncode"] != 1 or "internal compiler error" in record["stderr"].lower():
        return False
    errors = []
    for raw in record["stderr"].splitlines():
        try:
            diag = json.loads(raw)
        except json.JSONDecodeError:
            return False
        if diag.get("level") == "error":
            if not diag.get("spans") and diag.get("message", "").startswith("aborting due to "):
                continue
            errors.append(diag)
    return bool(errors) and all(
        (e.get("code") or {}).get("code") == code and any(
            s.get("is_primary") and Path(s.get("file_name", "")).name == filename
            and s["line_start"] <= line <= s["line_end"] for s in e.get("spans", [])
        ) for e in errors
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rustc", required=True)
    p.add_argument("--driver", type=Path, required=True)
    p.add_argument("--sysroot", required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    version = invoke([args.rustc, "-vV"])
    if version["returncode"] != 0 or f"commit-hash: {PIN}" not in version["stdout"].splitlines():
        raise RuntimeError("compiler pin mismatch")
    fixture = (ROOT / "fixture.rs").read_text()
    report = {"compiler": version, "fixture_sha256": digest(fixture), "cases": []}
    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        control = work / "control.rs"
        control.write_text(fixture)
        def compile_source(path):
            return invoke([args.rustc, "--edition=2021", "--crate-type=lib", "--crate-name=e2_probe",
                           "--emit=metadata", "--error-format=json", "-o", str(work / "out.rmeta"), str(path)])
        report["control"] = compile_source(control)
        driver = invoke([str(args.driver.resolve()), str(control), args.sysroot])
        report["driver"] = driver
        observed, public = {}, {}
        for line in driver["stdout"].splitlines():
            if line.startswith("E2\t"):
                _, ident, trait, full = line.split("\t")
                if ident in observed or ident not in CASES or trait not in ("true", "false") or full not in ("true", "false"):
                    raise ValueError("unexpected driver observation")
                observed[ident] = (trait == "true", full == "true")
            elif line.startswith("PUBLIC\t"):
                _, name, value = line.split("\t")
                if name in public or value not in ("true", "false"):
                    raise ValueError("unexpected public observation")
                public[name] = value == "true"
        for ident, (probe, accept, trait, full, code) in CASES.items():
            text = fixture + "pub fn probe() {\n    " + probe + "\n}\n"
            path = work / (ident + ".rs")
            path.write_text(text)
            result = compile_source(path)
            source_matches = (result["returncode"] == 0 if accept else
                              expected_rejection(result, fixture.count("\n") + 2, code, path.name))
            report["cases"].append({"id": ident, "source_sha256": digest(text),
                "expected_accept": accept, "expected_trait_only": trait, "expected_full": full,
                "source": result, "source_matches": source_matches,
                "observed_internal": observed.get(ident),
                "pass": source_matches and observed.get(ident) == (trait, full)})
    report["public_observations"] = public
    passed = sum(c["pass"] for c in report["cases"])
    ok = (report["control"]["returncode"] == 0 and driver["returncode"] == 0
          and passed == len(CASES)
          and public == {"generic-argument-distinguished": True,
                         "missing-argument-constructor-accepted": True,
                         "empty-argument-constructor-rejected": True})
    report["status"] = "pass" if ok else "fail"
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n")
    print(f"E2: {passed}/{len(CASES)} source/internal observations match; public observations={public}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
