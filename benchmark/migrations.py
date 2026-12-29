"""Run locked, isolated downstream API checks on compiler migrations."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
import time
import tomllib

ROOT = Path(__file__).resolve().parent
PINS = json.loads((ROOT / "dependencies.json").read_text())
TESTS = {
    "time": 'assert_eq!(time::Date::from_calendar_date(2024,time::Month::February,29).unwrap().ordinal(),60);',
    "rustc-serialize": 'assert_eq!(rustc_serialize::json::encode(&vec![1,2]).unwrap(),"[1,2]");',
    "itoa": 'assert_eq!(itoa::Buffer::new().format(-2147483648i32),"-2147483648");',
    "byteorder": 'use byteorder::{ByteOrder,BigEndian};assert_eq!(BigEndian::read_u16(&[1,3]),259);',
    "unicode-segmentation": 'use unicode_segmentation::UnicodeSegmentation;assert_eq!("e\\u{301}".graphemes(true).count(),1);',
}


def materialize(root, name):
    extra = ', features=["parsing"]' if name == "time" else ""
    deps = [name]
    if name == "time":
        deps.extend(["deranged", "powerfmt", "num-conv", "time-core"])
    manifest = f"""[package]
name = "client"
version = "0.1.0"
edition = "2021"
[dependencies]
{name} = {{ version = "={PINS[name]['version']}"{extra} }}
"""
    lock = f'version = 3\n[[package]]\nname="client"\nversion="0.1.0"\ndependencies=["{name}"]\n'
    for dep in deps:
        pin = PINS[dep]
        lock += f'[[package]]\nname="{dep}"\nversion="{pin["version"]}"\n'
        lock += f'source="registry+https://github.com/rust-lang/crates.io-index"\nchecksum="{pin["checksum"]}"\n'
        if dep == "time":
            lock += 'dependencies=["deranged","powerfmt","num-conv","time-core"]\n'
        if dep == "deranged":
            lock += 'dependencies=["powerfmt"]\n'
    (root / "Cargo.toml").write_text(manifest)
    (root / "Cargo.lock").write_text(lock)
    (root / "src").mkdir()
    (root / "src/lib.rs").write_text("#[test]\nfn contract() { " + TESTS[name] + " }\n")


def measure(name, version, root):
    identity = subprocess.check_output(["rustc", "+" + version, "-vV"], text=True)
    if f"release: {version}\n" not in identity:
        raise RuntimeError(identity)
    if version == "1.79.0":
        # Capture the resolver's exact graph before freezing the canonical lock.
        subprocess.run(["cargo", "+" + version, "fetch"], cwd=root, check=True, timeout=120)
        graph = tomllib.loads((root / "Cargo.lock").read_text())["package"]
        print("GRAPH", name, json.dumps(graph), flush=True)
        for package in graph:
            if package["name"] in PINS:
                pin = PINS[package["name"]]
                if (package["version"], package["checksum"]) != (pin["version"], pin["checksum"]):
                    raise RuntimeError("registered dependency changed")
    subprocess.run(["cargo", "+" + version, "fetch", "--locked"], cwd=root, check=True, timeout=120)
    record = {"project": name, "version": version, "commit": identity.split("commit-hash: ")[1].splitlines()[0]}
    for action in ("check", "clippy", "test"):
        start = time.monotonic()
        result = subprocess.run(["cargo", "+" + version, action, "--all-targets", "--locked",
                                 "--offline", "--message-format=json", "--target-dir", f"target/{version}/{action}"],
                                capture_output=True, cwd=root, timeout=180, text=True)
        events = [json.loads(line) for line in result.stdout.splitlines() if line.startswith("{")]
        diagnostics = [e["message"] for e in events if e["reason"] == "compiler-message"]
        errors = sorted({m["code"]["code"] for m in diagnostics if m["level"] == "error" and m.get("code")})
        if result.returncode not in (0, 101) or (result.returncode and not errors and "contract ... FAILED" not in result.stdout):
            raise RuntimeError(result.stderr + result.stdout[-800:])
        if not result.returncode and action == "test" and "contract ... ok" not in result.stdout:
            raise RuntimeError("test not executed")
        record[action] = {"exit": result.returncode, "errors": errors,
                          "warnings": sum(m["level"] == "warning" for m in diagnostics),
                          "seconds": round(time.monotonic() - start, 3)}
    print("MIGRATION", json.dumps(record), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prospective", action="store_true")
    args = parser.parse_args()
    releases = ("1.101.0", "1.102.0") if args.prospective else ("1.79.0", "1.80.0", "1.101.0")
    for project in TESTS:
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            materialize(folder, project)
            for tc in releases:
                measure(project, tc, folder)
