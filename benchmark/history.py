"""Reproduce reduced upstream cases with released rustc toolchains on Linux."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

VERSIONS = ("1.68.0", "1.69.0", "1.70.0", "1.71.1", "1.81.0", "1.91.0")
# Independently written witnesses. The issue number links the mechanism to upstream.
CASES = {
    137128: 'pub const r#move: usize = 6 * 7;',
    115423: 'pub fn render() -> String { format!("{}", 300u8) }',
    114730: """
struct Token(u8);
impl Token { pub const EMPTY: Token = Token(0); }
impl PartialEq<Token> for u8 {
    fn eq(&self, token: &Token) -> bool { token.0 == *self }
}
pub fn active(n: u8) -> bool { 5 == Token(n) }
""",
    112895: """
pub trait Table {
    type Entry<'t>: for<'u> PartialEq<Self::Entry<'u>> where Self: 't;
}
impl Table for u8 { type Entry<'t> = (&'t str, u32); }
""",
    112856: """
pub fn choose(ok: bool) {
    let _pair = if ok { (7u8, panic!("empty")) } else { (7u8, ()) };
}
""",
}


def observe(tc, source, root):
    proc = subprocess.run(
        ["rustc", "+" + tc, "--crate-name", "probe", "--crate-type=lib", "--edition=2021",
         "--emit=metadata", "--out-dir", str(root), "--error-format=json", "-"],
        input=source.encode(), capture_output=True, timeout=30)
    messages = [json.loads(line) for line in proc.stderr.splitlines()]
    errors = [m for m in messages if m["level"] == "error" and m["spans"]]
    if proc.returncode not in (0, 1) or bool(errors) != bool(proc.returncode):
        raise RuntimeError(proc.stderr.decode(errors="replace"))
    return {"accepted": proc.returncode == 0,
            "diagnostics": [{"level": m["level"], "code": (m.get("code") or {}).get("code"),
                             "message": m["message"]} for m in messages
                            if m["level"] in ("error", "warning") and m["spans"]]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install", action="store_true", help="install missing rustup releases")
    args = parser.parse_args()
    baseline = json.loads(Path(__file__).with_name("baseline.json").read_text())
    if set(baseline["cases"]) != {str(i) for i in CASES} or set(baseline["commits"]) != set(VERSIONS):
        raise SystemExit("incomplete benchmark baseline")
    changed = []
    with tempfile.TemporaryDirectory() as work:
        for version in VERSIONS:
            if args.install:
                subprocess.run(["rustup", "toolchain", "install", version, "--profile", "minimal"],
                               check=True, timeout=180)
            compiler = subprocess.check_output(["rustc", "+" + version, "-vV"], text=True)
            if f"release: {version}\n" not in compiler:
                raise RuntimeError(compiler)
            commit = baseline["commits"][version]
            if f"commit-hash: {commit}\n" not in compiler or "host: x86_64-unknown-linux-gnu\n" not in compiler:
                raise RuntimeError("benchmark expects the recorded compiler and x86_64 Linux host")
            for issue, source in CASES.items():
                result = observe(version, source, Path(work))
                expected = baseline["cases"][str(issue)]
                observed = [result["accepted"]] + [
                    d["level"] + ":" + (d["code"] or d["message"]) for d in result["diagnostics"]
                ]
                if (hashlib.sha256(source.encode()).hexdigest() != expected["sha256"]
                        or observed != expected["observations"][version]):
                    changed.append((issue, version))
                print(json.dumps({"issue": issue, "version": version, "compiler": compiler,
                                  "source_sha256": hashlib.sha256(source.encode()).hexdigest(),
                                  **result}), flush=True)

    if changed:
        raise SystemExit(f"Historical observations changed: {changed}")


if __name__ == "__main__":
    main()
