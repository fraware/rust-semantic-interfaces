"""Run from the repository root with the registered checkout at upstream/."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

PIN = "d4175cea6c42a3babe22c925799e6adbfb0b0bae"
ROOT = Path("downstream-evidence")
LINT = "clippy::len_zero"
OLD = "else if len > 0 {"
NEW = "else if bytes.len() > 0 {"
ADAPTER = Path("integrations/clippy")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def execute(name, args, toolchain=None, expected=0):
    """Preserve both streams even when a command returns an unexpected code."""
    env = os.environ.copy()
    if toolchain:
        env["RUSTUP_TOOLCHAIN"] = toolchain
    start = time.monotonic()
    proc = subprocess.run(args, env=env, capture_output=True, timeout=600)
    elapsed = time.monotonic() - start
    (ROOT / (name + ".stdout")).write_bytes(proc.stdout)
    (ROOT / (name + ".stderr")).write_bytes(proc.stderr)
    record = dict(command=args, toolchain=toolchain, seconds=elapsed, exit=proc.returncode)
    with (ROOT / "commands.jsonl").open("a") as log:
        print(json.dumps(record), file=log)
    print(name, round(elapsed, 3), proc.returncode, flush=True)
    require(proc.returncode == expected, f"{name}: {proc.stderr[-1200:]!r}")
    return proc.stdout.decode()


def locations(stream):
    """Read primary sites directly, independently of both kit parsers."""
    events = [json.loads(line) for line in stream.splitlines() if line.strip()]
    require([e["success"] for e in events if e["reason"] == "build-finished"]
            == [True], "missing successful build")
    require(any(e["reason"] == "compiler-artifact" and e["target"]["name"] == "rustc_hash"
                for e in events), "missing rustc_hash artifact")
    hits = []
    for event in events:
        if event["reason"] != "compiler-message":
            continue
        msg = event["message"]
        if (msg.get("code") or {}).get("code") == LINT:
            span, = [s for s in msg["spans"] if s["is_primary"]]
            hits.append((span["file_name"], span["line_start"], span["column_start"]))
    return sorted(set(hits))


def main():
    ROOT.mkdir()
    rev = execute("revision", ["git", "-C", "upstream", "rev-parse", "HEAD"]).strip()
    require(rev == PIN, "unexpected upstream checkout")
    work = ROOT / "work"
    work.mkdir()
    shutil.copyfile(ADAPTER / "probe.py", work / "probe.py")
    plan = json.loads((ADAPTER / "compatibility.json").read_text())
    plan.update(project="rustc-hash-short-input", cases=[])
    base = work / "original"
    listing = execute("tracked", ["git", "-C", "upstream", "ls-files", "-z"])
    for filename in listing.rstrip("\0").split("\0"):
        src = Path("upstream") / filename
        require(src.is_file() and not src.is_symlink(), "unsupported checkout entry")
        dest = base / filename
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
    require(not execute("diff", ["git", "-C", "upstream", "diff", "HEAD", "--exit-code"]),
            "dirty source")
    first = plan["variants"][0]["toolchain"]
    execute("setup", ["cargo", "fetch", "--manifest-path", str(base / "Cargo.toml")], first)
    changed = work / "changed"
    shutil.copytree(base, changed)
    source = changed / "src/lib.rs"
    body = source.read_text()
    require(body.count(OLD) == 1 and body.splitlines()[278].strip() == "} " + OLD,
            "unexpected short-input branch")
    source.write_text(body.replace(OLD, NEW))
    plan["inputs"] = [
        dict(path=str(p.relative_to(work)), sha256=hashlib.sha256(p.read_bytes()).hexdigest())
        for p in sorted(work.rglob("*")) if p.is_file()
    ]
    for case in ("original", "changed"):
        plan["cases"].append(dict(id=case, argv=["python3", "probe.py", case + "/Cargo.toml", LINT],
                                  expected={"decisions": {LINT + ".present": False,
                                                          LINT + ".count": 0}}))
    manifest = work / "plan.json"
    manifest.write_text(json.dumps(plan, indent=2))
    native = {}
    for variant in plan["variants"]:
        pin = variant["toolchain"]
        identity = execute(pin, ["rustc", "-vV"], pin)
        require("commit-hash: " + variant["rustc_commit"] in identity.splitlines(), "pin drift")
        execute(pin + "-clippy", ["cargo", "clippy", "--version"], pin)
        for case in plan["cases"]:
            key = variant["id"] + "-" + case["id"]
            with tempfile.TemporaryDirectory() as target:
                stream = execute(key, ["cargo", "clippy", "--offline", "--locked",
                                      "--manifest-path", str(work / case["argv"][2]),
                                      "--target-dir", target, "--message-format=json",
                                      "--all-targets"], pin)
            native[key] = locations(stream)
    print("Native primary sites", native, flush=True)
    out = ROOT / "report"
    kit = [sys.executable, "-m", "compatkit"]
    execute("check", kit + ["check", str(manifest), "--out", str(out)], expected=1)
    execute("verify", kit + ["verify", str(out)])
    audit = json.loads(execute("audit", [
        sys.executable, "integrations/native_audit.py", "clippy", str(out)]))
    findings = {f"{row['variant']}-{row['case']}": [
        (s["file"], s["line"], s["column"]) for s in row["sites"]]
        for row in audit["clippy_findings"]}
    require(findings == native, "audited locations disagree with direct Clippy")
    report = json.loads((out / "report.json").read_text())
    require([v["id"] for v in report["variants"]] == [v["id"] for v in plan["variants"]],
            "variant mismatch")
    for variant in report["variants"]:
        require(not variant["changed_inputs"], "source drift")
        require([c["case"] for c in variant["cases"]] == ["original", "changed"], "case mismatch")
        for case in variant["cases"]:
            name = case["case"]
            key = variant["id"] + "-" + name
            log = out / "logs" / variant["id"] / f"case-{name}.stderr.txt"
            stream = log.read_text().split("CARGO_CLIPPY_NATIVE_STDOUT_BEGIN\n")[1]
            sites = locations(stream.split("CARGO_CLIPPY_NATIVE_STDERR_BEGIN\n")[0])
            require(sites == native[key], f"{key}: native disagreement")
            expected = [] if name == "original" else [("src/lib.rs", 279)]
            require([(path, line) for path, line, _ in sites] == expected, f"{key}: wrong site")
            status = "pass" if name == "original" else "semantic_regression"
            require(case["status"] == status, f"{key}: unexpected classification")
    (ROOT / "sites.json").write_text(json.dumps(native, indent=2))
    print("Matched four native decisions and both injected regression sites.")


if __name__ == "__main__":
    main()
