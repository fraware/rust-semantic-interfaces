"""Generate a self-contained v1 check for a standalone Rust library."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def prepare(source: Path, before: str, after: str, edition: str, out: Path) -> Path:
    """Freeze a copy of the input and this adapter in a new directory."""
    if before == after:
        raise ValueError("choose two different toolchain labels")
    if not source.is_file() or source.suffix != ".rs":
        raise ValueError("expected one standalone .rs library file")
    data = {"lib.rs": source.read_bytes(), "compiler.py": Path(__file__).read_bytes()}
    plan = {
        "schema_version": 1,
        "project": "library-compatibility",
        "variants": [{"id": name, "toolchain": tc}
                     for name, tc in (("before", before), ("after", after))],
        "inputs": [{"path": name, "sha256": hashlib.sha256(raw).hexdigest()}
                   for name, raw in data.items()],
        "cases": [{"id": "library", "argv": ["python3", "-I", "compiler.py", edition],
                   "expected": {"decisions": {"accepted": True, "error_codes": []}}}],
    }
    out.mkdir(parents=True, exist_ok=False)
    for name, raw in data.items():
        (out / name).write_bytes(raw)
    manifest = out / "check.json"
    manifest.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    return manifest


def observe(status: int, stderr: bytes) -> dict:
    """Only classify a rejected build when rustc emitted a coded error."""
    if status == 0:
        return {"accepted": True, "error_codes": []}
    if status != 1:
        raise ValueError(f"rustc exited with status {status}")
    codes = set()
    for line in stderr.splitlines():
        diagnostic = json.loads(line)
        if not isinstance(diagnostic, dict):
            raise ValueError("unexpected compiler diagnostic")
        if diagnostic.get("level") == "error":
            code = diagnostic.get("code")
            if isinstance(code, dict) and re.fullmatch(r"E[0-9]{4}", str(code.get("code"))):
                codes.add(code["code"])
    if not codes:
        raise ValueError("no coded Rust error, inspect the compiler log")
    return {"accepted": False, "error_codes": sorted(codes)}


def main(edition: str) -> int:
    with tempfile.TemporaryDirectory() as work:
        result = subprocess.run(
            ["rustc", "--crate-type=lib", "--edition", edition, "--emit=metadata",
             "--error-format=json", "--out-dir", work, "lib.rs"],
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, check=False,
        )
    sys.stderr.buffer.write(result.stderr)
    try:
        decisions = observe(result.returncode, result.stderr)
    except ValueError as exc:
        print(f"compiler observation unavailable: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({"schema_version": 1, "decisions": decisions, "unsupported": []}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
