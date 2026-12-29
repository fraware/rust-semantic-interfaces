"""Reproduce the second register cohort with isolated compiler-only trials."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
GROUPS = {
    "types": {166229: [99, 100, 101], 162109: [98, 99, 101], 164571: [90, 91, "nightly-2026-12-18"],
              157565: [53, 54, 101]},
    "analysis": {147285: [89, 90, 95], 145185: [88, 89, 95], 144060: [88, 90, 95],
                 150464: [87, 88, 95], 151791: [85, 88, 90, 92, 93, 95]},
    "docs": {149786: [92, 93, 101], 136777: [84, 85, 101], 134221: [81, 82, 101]},
    "targets": {142541: [37, 81, 95], 115377: [51, 52, 81], 148347: [90, 91, 95]},
}
SOURCES = {
    157565: "#[cfg(any())] type Unused = dyn + dyn; fn main() {}",
    164571: 'pub trait Sample { #[export_name="tick"] extern "C" fn tick() {} } fn main() {}',
    134221: '//! ```rust\n//! #![feature(\n//!    missing_feature, // comment\n//! )]\n//! ```',
    136777: '/// See [second].\npub use std::debug_assert as first;\n'
            '/// See [first].\npub use std::debug_assert as second;\n',
}


def run(args, cwd, check=True):
    return subprocess.run(args, cwd=cwd, text=True, capture_output=True, timeout=180, check=check)


def source(issue):
    if issue in SOURCES:
        return SOURCES[issue].encode()
    path, blob = json.loads((ROOT / "upstream.json").read_text())[str(issue)]
    ref = 148347 if issue == 1 else issue
    entry, = [line for line in (ROOT / "REGISTER.md").read_text().splitlines()
              if line.startswith(f"| [{ref}]")]
    commit = re.search(r"/commit/([0-9a-f]{40})", entry)[1]
    url = f"https://raw.githubusercontent.com/rust-lang/rust/{commit}/{path}"
    with urlopen(url, timeout=45) as response:
        data = response.read()
    if hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() != blob:
        raise ValueError(f"unverified fixture {path}")
    return data


def measure(issue, version, root):
    rustc = ["rustc", "+" + version]
    rustdoc = ["rustdoc", "+" + version]
    if issue == 149786:
        sysroot = Path(run(rustc + ["--print", "sysroot"], root).stdout.strip())
        page = (sysroot / "share/doc/rust/html/std/primitive.usize.html").read_text()
        pos = page.index('id="method.checked_add"')
        block = page[pos:page.index("</details>", pos)]
        return {"width": bool(re.search(r"64-bit|target_pointer_width", block[:1600])),
                "portability": re.findall(r'(?i).{0,30}64-bit.{0,30}', block[:1600])[:2]}
    if issue == 136777:
        run(rustdoc + ["--edition=2021", "--crate-name", "probe", "-o", ".", "main.rs"], root)
        html = (root / "probe/index.html").read_text()
        return {"links": re.findall(r'href="([^"]+)"[^>]*>(first|second)</a>', html)}
    if issue == 134221:
        p = run(rustdoc + ["--edition=2021", "--test", "main.rs"], root, False)
        return {"exit": p.returncode, "tests": re.findall(r"\d+ (?:failed|passed)", p.stdout),
                "feature": "missing_feature" in p.stdout}
    flags = ["--edition", "2015" if issue in (142541, 157565, 115377) else
             "2024" if issue == 147285 else "2021", "--emit=metadata"]
    if issue == 151791:
        flags = ["--edition=2021", "-Copt-level=1", "-Cdebug-assertions=on", "--emit=obj"]
    if issue == 148347:
        target = "wasm32-wasip1"
        (root / "aux.rs").write_bytes(source(1))
        run(rustc + ["--edition=2021", "--target", target, "--crate-name", "link_name_in_foreign_crate",
                     "--crate-type=rlib", "aux.rs"], root)
        flags = ["--target", target, "--edition=2021", "--crate-type=cdylib", "-L", ".", "-o", "main.wasm"]
    p = run(rustc + ["main.rs", "--error-format=json", *flags], root, False)
    events = [json.loads(line) for line in p.stderr.splitlines()]
    if p.returncode not in (0, 1):
        raise RuntimeError(f"unexpected compiler status {p.returncode}")
    result = {"exit": p.returncode, "diagnostics": [
        [(d.get("code") or {}).get("code"), d["message"][:85]] for d in events
        if d["level"] in ("error", "warning") and (d.get("spans") or "linking" in d["message"])]}
    if issue == 148347 and not p.returncode:
        result["import"] = b"\x04test\x05close" in (root / "main.wasm").read_bytes()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("group", choices=GROUPS)
    parser.add_argument("--install", action="store_true")
    args = parser.parse_args()
    seen = {}
    baseline = json.loads((ROOT / "register-baseline.json").read_text())
    inventory = {str(issue): {v if isinstance(v, str) else f"1.{v}.0" for v in minors}
                 for group in GROUPS.values() for issue, minors in group.items()}
    if inventory != {key: set(rows) for key, rows in baseline.items()}:
        raise ValueError("incomplete or unexpected register baseline")
    changed = []
    for issue, minors in GROUPS[args.group].items():
        fixture = source(issue) if issue != 149786 else b""
        for minor in minors:
            version = minor if isinstance(minor, str) else f"1.{minor}.0"
            with tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                if version not in seen:
                    if args.install:
                        options = ["rustup", "toolchain", "install", version, "--profile", "minimal"]
                        if args.group == "targets" and minor >= 90:
                            options += ["--target", "wasm32-wasip1"]
                        if args.group == "docs" and minor in GROUPS["docs"][149786]:
                            options += ["--component", "rust-docs"]
                        subprocess.run(options, check=True, timeout=240)
                    identity = run(["rustc", "+" + version, "-vV"], folder).stdout
                    seen[version] = re.search(r"commit-hash: ([0-9a-f]{40})", identity)[1]
                (folder / "main.rs").write_bytes(fixture)
                result = measure(issue, version, folder)
                print("TRIAL", json.dumps([issue, version, seen[version], result]), flush=True)
                expected = baseline[str(issue)][version]
                if seen[version] != expected["compiler"] or json.loads(json.dumps(result)) != expected["observation"]:
                    changed.append((issue, version))
    if changed:
        raise SystemExit(f"registered observations changed: {changed}")


if __name__ == "__main__":
    main()
