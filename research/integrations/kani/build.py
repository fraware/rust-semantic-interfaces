"""Reproducibly build two exact stock upstream Kani revisions for the pilot.

This is a user-selected consumer build command, not part of the compatibility
kit core. It installs CBMC via pinned Kani's own Ubuntu setup script; run only
in a trusted isolated GitHub Actions runner or similarly approved environment.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys

KANI = {
    "nightly-2026-11-23": (
        "9bf41c80c4f6aa222b437f0bcf80d15c632b2867",
        "137d1d49458b73b7b85d2c1599d8730886d65e47",
    ),
    "nightly-2026-12-18": (
        "e5998cb6b4294dc57ae6c0f9fa95474832b7c632",
        "78147363537551730187a46a130ed2bc2b08a8bd",
    ),
}
SOURCE_BLOB = "f596a18456566af93a404c4fd57d439c5d759a06"
DEPS_BLOB = "dc41cf7639053cf1744a33a0887abb0e7c4f3b94"


def command(argv: list[str], *, cwd: Path | None = None,
            env: dict[str, str] | None = None) -> str:
    """Run a pinned command; print native output on stderr for original audit."""
    print("KANI_BUILD_COMMAND " + repr(argv), file=sys.stderr, flush=True)
    subprocess.run(argv, cwd=cwd, env=env, check=True, stdout=sys.stderr, stderr=sys.stderr)
    return ""


def text(argv: list[str], *, cwd: Path | None = None,
         env: dict[str, str] | None = None) -> str:
    return subprocess.check_output(argv, cwd=cwd, env=env, text=True).strip()


def build_env() -> dict[str, str]:
    """Account for Rust's compiler-development library path, not only its channel."""
    sysroot = text(["rustc", "--print", "sysroot"])
    library = Path(sysroot) / "lib"
    if not library.is_dir() or not list(library.glob("libLLVM-*")):
        raise ValueError(f"rustc-dev/LLVM component missing in sysroot {sysroot}")
    env = os.environ.copy()
    for var in ("LD_LIBRARY_PATH", "LIBRARY_PATH"):
        env[var] = str(library) + (os.pathsep + env[var] if env.get(var) else "")
    return env


def workdir() -> tuple[Path, str, str]:
    tc = os.environ.get("RUSTUP_TOOLCHAIN")
    if tc not in KANI:
        raise ValueError(f"unapproved Kani toolchain {tc!r}")
    sha, compiler = KANI[tc]
    actual = text(["rustc", "-vV"])
    match = re.search(r"^commit-hash:\s*([0-9a-f]{40})$", actual, re.MULTILINE)
    if not match or match.group(1) != compiler:
        raise ValueError(f"unexpected rustc hash for {tc}: {actual}")
    return Path(__file__).resolve().parent / "_work" / tc, sha, compiler


def main() -> int:
    target, sha, _ = workdir()
    if target.exists():
        raise ValueError(f"refusing stale or reused Kani checkout: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    command(["git", "init", "-q", str(target)])
    command(["git", "-C", str(target), "remote", "add",
             "origin", "https://github.com/model-checking/kani.git"])
    command(["git", "-C", str(target), "fetch", "--depth=1", "origin", sha])
    command(["git", "-C", str(target), "checkout", "--detach", "FETCH_HEAD"])
    if text(["git", "-C", str(target), "rev-parse", "HEAD"]) != sha:
        raise ValueError("Kani checkout changed")
    if text(["git", "-C", str(target), "rev-parse",
             "HEAD:kani-compiler/src/kani_middle/resolve.rs"]) != SOURCE_BLOB:
        raise ValueError("pinned Kani resolver identity changed")
    if text(["git", "-C", str(target), "rev-parse", "HEAD:kani-dependencies"]) != DEPS_BLOB:
        raise ValueError("pinned Kani dependency tree identity changed")
    command(["git", "-C", str(target), "submodule", "update",
             "--init", "--depth=1", "charon"])
    print("KANI_CHARON_REV", text(["git", "-C", str(target), "submodule", "status", "charon"]),
          file=sys.stderr)
    if text(["git", "-C", str(target), "status", "--porcelain"]):
        raise ValueError("stock Kani working tree was unexpectedly dirty")
    command(["bash", "scripts/setup/ubuntu/install_cbmc.sh"], cwd=target)
    cbmc = text(["cbmc", "--version"])
    if not re.search(r"^6\.11\.0(?:\s|$)", cbmc):
        raise ValueError(f"unexpected CBMC backend version: {cbmc}")
    env = build_env()
    command(["cargo", "build-dev", "--", "--locked"], cwd=target, env=env)
    binary = target / "target/kani/bin/kani-compiler"
    driver = target / "target/kani/bin/kani-driver"
    if not binary.is_file() or not driver.is_file():
        raise ValueError("Kani build completed without native compiler and driver")
    h = hashlib.sha256(binary.read_bytes()).hexdigest()
    print("KANI_STOCK_SOURCE", sha, file=sys.stderr)
    print("KANI_COMPILER_BIN_SHA256", h, file=sys.stderr)
    print("KANI_BACKEND_VERSION", cbmc, file=sys.stderr)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"KANI_CONSUMER_BUILD_ERROR {exc}", file=sys.stderr)
        raise SystemExit(3) from exc
