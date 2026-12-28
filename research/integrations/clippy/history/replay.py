"""Replay anofox-regression #20 in an isolated function on Linux, from repo root."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

PINS = {
    "1.86.0": "05f9846f893b09a1be1fc8560e33fc3c815cfecb",
    "1.87.0": "17067e9ac6d7ecb70e50f92c1944e545188d2359",
    "1.89.0": "29483883eed69d5fb4db01964cdf2af4d86e9cb2",
    "1.90.0": "1159e78c4747b02ef996e55082b704c09b970588"
}
REVS = {"v0.5.6": "f9d6acbd4f6378c09c8182be24a90790f7ce523a",
        "v0.5.7": "19778ac598607fba7cfcfefa0cea3417e23ca5c0"}
OUT = Path("p12-evidence")
WORK = OUT / "work"
LINT = "clippy::manual_is_multiple_of"
CASES = ("exposed", "fixed", "msrv")
VERSIONS = ("1.89.0", "1.90.0")
PY = sys.executable


def check(ok, detail):
    if not ok:
        raise ValueError(detail)


def run(name, args, version=None, codes=(0,)):
    """Time the subprocess only. Retain the command and both streams."""
    env = os.environ.copy()
    if version:
        env["RUSTUP_TOOLCHAIN"] = version
    start = time.perf_counter_ns()
    proc = subprocess.run(args, capture_output=True, env=env, timeout=180)
    seconds = (time.perf_counter_ns() - start) / 1e9
    for channel in ("stdout", "stderr"):
        (OUT / f"{name}.{channel}").write_bytes(getattr(proc, channel))
    with (OUT / "commands.jsonl").open("a") as f:
        print(json.dumps(dict(name=name, argv=args, version=version,
                              seconds=seconds, exit=proc.returncode)), file=f)
    check(proc.returncode in codes, (name, proc.returncode, proc.stderr[-1000:]))
    return proc, seconds


def prepare():
    WORK.mkdir(parents=True)
    for pin, sha in PINS.items():
        identity, _ = run(pin, ["rustc", "-vV"], pin)
        check("commit-hash: " + sha in identity.stdout.decode().splitlines(), pin)
    for pin in VERSIONS:
        help_text, _ = run(pin + "-registry", ["clippy-driver", "-W", "help"], pin)
        registered = any(line.split()[:1] == [LINT.replace("_", "-")]
                         for line in help_text.stdout.decode().splitlines())
        print("registered", pin, registered, flush=True)
        check(registered == (pin == VERSIONS[1]), "unexpected registry")
    sources = {}
    for version, rev in REVS.items():
        head, _ = run(version, ["git", "-C", version, "rev-parse", "HEAD"])
        check(head.stdout.decode().strip() == rev, version)
        blob, _ = run(version + "-source", ["git", "-C", version, "show",
                                            rev + ":src/solvers/ransac.rs"])
        lines = blob.stdout.decode().splitlines(keepends=True)
        fragment = "".join(lines[245:254 if version == "v0.5.6" else 256])
        check(fragment.startswith("fn median_in_place(") and fragment.endswith("}\n"), fragment)
        sources[version] = "#![allow(dead_code)]\n" + fragment
        (OUT / (version + ".rs")).write_text(sources[version])
        shutil.copyfile(Path(version) / "LICENSE", OUT / (version + "-LICENSE"))
    fixed = sources["v0.5.7"]
    allow = f"    #[allow({LINT})]\n"
    check(fixed.count(allow) == 1, "allow mismatch")
    exposed = fixed.replace(allow, "")
    shutil.copyfile("integrations/clippy/probe.py", WORK / "probe.py")
    cases = []
    for case in CASES:
        root = WORK / case
        (root / "src").mkdir(parents=True)
        (root / "src/lib.rs").write_text(fixed if case == "fixed" else exposed)
        minimum = 'rust-version = "1.86"\n' if case == "msrv" else ""
        (root / "Cargo.toml").write_text(
            '[package]\nname = "median"\nversion = "0.1.0"\nedition = "2021"\n' + minimum)
        manifest = str(root / "Cargo.toml")
        run("lock-" + case, ["cargo", "generate-lockfile", "--offline",
                             "--manifest-path", manifest], VERSIONS[0])
        cases.append(dict(id=case, argv=["python3", "probe.py", case + "/Cargo.toml", LINT],
                          expected={"decisions": {LINT + ".present": False, LINT + ".count": 0}}))
    inputs = [dict(path=str(p.relative_to(WORK)), sha256=hashlib.sha256(p.read_bytes()).hexdigest())
              for p in sorted(WORK.rglob("*")) if p.is_file()]
    variants = [dict(id="r" + pin.replace(".", "-"), toolchain=pin, rustc_commit=PINS[pin])
                for pin in VERSIONS]
    plan = dict(project="median", schema_version=1, inputs=inputs, variants=variants, cases=cases)
    (WORK / "plan.json").write_text(json.dumps(plan, indent=2))


def compile_source(name, pin, fails):
    proc, _ = run(name + "-" + pin, ["rustc", "--crate-name", "median", "--crate-type=lib",
                   "--edition=2021", "--emit=metadata", "--error-format=json",
                   str(OUT / (name + ".rs")), "-o", str(OUT / "test.rmeta")], pin, (1,) if fails else (0,))
    errors = [json.loads(line) for line in proc.stderr.splitlines()]
    codes = [d["code"]["code"] for d in errors if d.get("code") and d["level"] == "error"]
    print(name, pin, codes, flush=True)
    check(codes == (["E0658"] if fails else []), errors)
    if fails:
        check(any("is_multiple_of" in t["text"] for d in errors
                  if (d.get("code") or {}).get("code") == "E0658"
                  for s in d["spans"] if s["is_primary"] for t in s["text"]), "wrong E0658")


def direct(i):
    elapsed = 0
    findings = {}
    for pin in VERSIONS:
        for case in CASES:
            with tempfile.TemporaryDirectory() as target:
                proc, cost = run(f"native-{i}-{pin}-{case}", [
                    "cargo", "clippy", "--locked", "--offline", "--all-targets",
                    "--manifest-path", str(WORK / case / "Cargo.toml"),
                    "--target-dir", target, "--message-format=json", "--", "-D", "warnings"],
                    pin, (0, 101))
            elapsed += cost
            events = [json.loads(line) for line in proc.stdout.splitlines()]
            check([e["success"] for e in events if e["reason"] == "build-finished"]
                  == [proc.returncode == 0], "incomplete build")
            messages = [e["message"] for e in events if e["reason"] == "compiler-message"]
            errors = {d["code"]["code"] for d in messages if d["level"] == "error" and d.get("code")}
            sites = {(s["file_name"], s["line_start"], s["column_start"])
                     for d in messages if (d.get("code") or {}).get("code") == LINT
                     for s in d["spans"] if s["is_primary"]}
            if i == 0:
                print(pin, case, proc.returncode, errors, sites, flush=True)
            expected = pin == VERSIONS[1] and case == "exposed"
            check(bool(proc.returncode) == bool(errors), "unclassified native failure")
            check(errors == ({LINT} if expected else {"unknown_lints"}
                             if (pin, case) == (VERSIONS[0], "fixed") else set()), errors)
            check([(p, n) for p, n, _ in sites] == ([("src/lib.rs", 6)] if expected else []), sites)
            findings[("r" + pin.replace(".", "-"), case)] = sites
    return elapsed, findings


def kit(i):
    out = OUT / f"report-{i}"
    _, cost = run(f"check-{i}", [PY, "-m", "compatkit", "check", str(WORK / "plan.json"),
                                 "--out", str(out)], codes=(1,))
    _, verify = run(f"verify-{i}", [PY, "-m", "compatkit", "verify", str(out)])
    audit, replay = run(f"audit-{i}", [PY, "integrations/native_audit.py", "clippy", str(out)])
    rows = json.loads(audit.stdout)["clippy_findings"]
    report = json.loads((out / "report.json").read_text())
    for arm in report["variants"]:
        check(not arm["changed_inputs"], "drift")
        for case in arm["cases"]:
            hit = arm["id"] == "r1-90-0" and case["case"] == "exposed"
            check(case["status"] == ("semantic_regression" if hit else "pass"), case)
    return cost + verify + replay, {(r["variant"], r["case"]): {
        (s["file"], s["line"], s["column"]) for s in r["sites"]} for r in rows}


def capability_check():
    """Repeat outside the timing series with explicit registry enforcement."""
    plan = json.loads((WORK / "plan.json").read_text())
    for case in plan["cases"]:
        case["argv"].insert(2, "--require-lint")
    strict = WORK / "strict.json"
    strict.write_text(json.dumps(plan, indent=2))
    out = OUT / "strict"
    run("strict-check", [PY, "-m", "compatkit", "check", str(strict), "--out", str(out)], codes=(1,))
    run("strict-verify", [PY, "-m", "compatkit", "verify", str(out)])
    audit, _ = run("strict-audit", [PY, "integrations/native_audit.py", "clippy", str(out)])
    report = json.loads((out / "report.json").read_text())
    statuses = [[c["status"] for c in arm["cases"]] for arm in report["variants"]]
    print("strict", statuses, flush=True)
    check(statuses == [["coverage_gap"] * 3, ["semantic_regression", "pass", "pass"]], statuses)
    rows = json.loads(audit.stdout)["clippy_findings"]
    check([r["registered"] for r in rows] == [False] * 3 + [True] * 3, rows)
    check(rows[3]["sites"][0]["line"] == 6, rows)


def validate_repair():
    """Exercise the minimum-version control and both participant views."""
    from trial import packets

    root = WORK / "msrv"
    run("floor", ["cargo", "check", "--locked", "--offline", "--manifest-path",
                  str(root / "Cargo.toml"), "--target-dir", str(OUT / "target")], "1.86.0")
    shutil.rmtree(OUT / "target")
    src = OUT / "median_tests.rs"
    src.write_text((root / "src/lib.rs").read_text() + """
#[test]
fn central_values() {
    assert_eq!(median_in_place(&mut [3., 1., 2.]), 2.);
    assert_eq!(median_in_place(&mut [4., 1., 3., 2.]), 2.5);
}
""")
    with tempfile.TemporaryDirectory() as tmp:
        binary = str(Path(tmp) / "tests")
        run("build-tests", ["rustc", "--edition=2021", "--test", str(src), "-o", binary], "1.86.0")
        run("run-tests", [binary])
    views = packets(OUT)
    check(views["augmented"].startswith(views["native"]), "different shared evidence")
    check("coverage_gap" in views["augmented"] and "coverage_gap" not in views["native"],
          "trial packet contamination")
    check(LINT in views["native"], "missing native warning")
    print("Minimum Cargo check, odd/even smoke tests and trial packets passed.")


def main():
    prepare()
    for name in REVS:
        for pin in ("1.86.0", "1.87.0"):
            compile_source(name, pin, name == "v0.5.6" and pin == "1.86.0")
    deltas = []
    for i in range(4):
        order = (direct, kit) if i % 2 == 0 else (kit, direct)
        results = {fn.__name__: fn(i) for fn in order}
        native, a = results["direct"]
        checked, b = results["kit"]
        check(a == b and len(b) == 6, (a, b))
        deltas.append(checked - native)
        print("pair", i, native, checked, deltas[-1], flush=True)
    print("median overhead", statistics.median(deltas), flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        crate = Path(tmp) / "crate"
        shutil.copytree(WORK / "exposed", crate)
        run("autofix", ["cargo", "clippy", "--fix", "--allow-no-vcs", "--allow-dirty",
                        "--offline", "--locked", "--manifest-path", str(crate / "Cargo.toml"),
                        "--target-dir", str(Path(tmp) / "target")], VERSIONS[1])
        fixed = (crate / "src/lib.rs").read_text()
        (OUT / "autofix.rs").write_text(fixed)
        check("n.is_multiple_of(2)" in fixed, fixed)
        compile_source("autofix", "1.86.0", True)
        compile_source("autofix", "1.87.0", False)
    capability_check()
    validate_repair()


if __name__ == "__main__":
    main()
