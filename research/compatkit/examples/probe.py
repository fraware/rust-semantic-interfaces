"""Minimal real-rustc adapter for the compatibility runner's JSON protocol.

Compiles and executes a trusted fixture under RUSTUP_TOOLCHAIN using rustc.
This smoke adapter exercises the runner and Rust method dispatch; it does not
claim to be an independent static analysis or a universal semantic oracle.
"""
from pathlib import Path
import subprocess
import sys
import tempfile


def main(args: list[str]) -> int:
    if len(args) != 1:
        print("usage: python3 probe.py fixtures/trait_dispatch.rs", file=sys.stderr)
        return 2
    source = Path(args[0]).resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="rust-semantic-smoke-") as work:
        binary = Path(work) / "probe"
        compilation = subprocess.run(
            ["rustc", "--edition=2024", "-o", str(binary), str(source)],
            text=True, capture_output=True, timeout=120, check=False,
        )
        if compilation.returncode:
            print(compilation.stderr, file=sys.stderr)
            return compilation.returncode
        execution = subprocess.run(
            [str(binary)], text=True, capture_output=True, timeout=30, check=False,
        )
        if execution.returncode:
            print(execution.stderr, file=sys.stderr)
            return execution.returncode
        sys.stdout.write(execution.stdout)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
