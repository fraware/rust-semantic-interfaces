"""Build the standalone kit from a positive file inventory in a clean directory."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import tomllib
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
MODULES = "__init__ __main__ audit behavior binding cli compiler contracts diagnose observations refine resolution runner schema workspace"
RUNTIME = {f"compatkit/{name}.py" for name in MODULES.split()} | {
    "compatkit/examples/smoke.json", "compatkit/examples/pinned-nightlies.json",
    "compatkit/examples/probe.py", "compatkit/examples/fixtures/trait_dispatch.rs",
}
SOURCE = RUNTIME | {
    "README.md", "CHANGELOG.md", "CONTRIBUTING.md", "LICENSE", "CITATION.cff",
    "pyproject.toml", "MANIFEST.in", "ci/check.sh", "ci/workspace.sh", "ci/package.py",
    "compatkit/tests/__init__.py", "compatkit/tests/test_audit.py",
    "compatkit/tests/test_runner.py", "compatkit/tests/test_schema.py", "compatkit/tests/test_compiler.py", "compatkit/tests/test_workspace.py", "compatkit/tests/test_contracts.py", "compatkit/tests/test_refine.py",
}


def stage(directory: Path, archive: Path) -> None:
    """The source ZIP has fixed timestamps, order and file modes."""
    with ZipFile(archive, "x") as output:
        for name in sorted(SOURCE):
            path = ROOT / name
            if path.resolve(strict=True) != path or not path.is_file():
                raise ValueError(f"Expected regular file at {name}")
            data = path.read_bytes()
            target = directory / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            output.writestr(info, data)


def inspect_sdist(path: Path) -> None:
    """Only setuptools metadata may supplement the explicit source list."""
    seen = set()
    with tarfile.open(path) as archive:
        for member in archive:
            if member.isdir():
                continue
            prefix, _, name = member.name.partition("/")
            if prefix != path.name.removesuffix(".tar.gz") or not member.isfile() or name in seen:
                raise ValueError(f"Invalid source member {member.name}")
            seen.add(name)
            if name in SOURCE:
                if archive.extractfile(member).read() != (ROOT / name).read_bytes():
                    raise ValueError(f"Changed source member {name}")
            elif name not in {"PKG-INFO", "setup.cfg"} and not (
                name.startswith("rust_semantic_compatibility_kit.egg-info/") and name.count("/") == 1
            ):
                raise ValueError(f"Unexpected source member {name}")
    if SOURCE - seen:
        raise ValueError(f"Missing files {SOURCE - seen}")


def normalize_sdist(path: Path) -> None:
    """Remove host account names and build times from the checked source tarball."""
    output = path.with_suffix(".tmp")
    with tarfile.open(path) as source, output.open("wb") as stream:
        with gzip.GzipFile(filename="", mode="wb", fileobj=stream, mtime=0) as compressed:
            with tarfile.open(fileobj=compressed, mode="w") as archive:
                for member in sorted(source, key=lambda item: item.name):
                    member.mtime = 315532800
                    member.uid = member.gid = 0
                    member.uname = member.gname = ""
                    member.mode = 0o755 if member.isdir() else 0o644
                    member.pax_headers = {}
                    archive.addfile(member, source.extractfile(member) if member.isfile() else None)
    output.replace(path)


def inspect_wheel(path: Path) -> None:
    with ZipFile(path) as archive:
        files = archive.namelist()
        payload = {f for f in files if ".dist-info/" not in f}
        if payload != RUNTIME or len(files) != len(set(files)):
            raise ValueError(f"Unexpected wheel inventory {payload ^ RUNTIME}")
        for name in RUNTIME:
            if archive.read(name) != (ROOT / name).read_bytes():
                raise ValueError(f"Changed wheel member {name}")
        notice, = [f for f in files if f.endswith(".dist-info/licenses/LICENSE")]
        if archive.read(notice) != (ROOT / "LICENSE").read_bytes():
            raise ValueError("MIT notice mismatch")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new directory for verified artifacts")
    out = parser.parse_args().output.resolve()
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    with tempfile.TemporaryDirectory() as work:
        source = Path(work) / "source"
        dist = Path(work) / "dist"
        dist.mkdir()
        stage(source, dist / f"{project['name']}-{project['version']}.zip")
        env = dict(os.environ, SOURCE_DATE_EPOCH="315532800")
        subprocess.run([sys.executable, "-c",
                        "import setuptools.build_meta as backend, sys; backend.build_sdist(sys.argv[1])",
                        str(dist)], check=True, cwd=source, env=env)
        sdist, = dist.glob("*.tar.gz")
        inspect_sdist(sdist)
        normalize_sdist(sdist)
        inspect_sdist(sdist)
        subprocess.run([sys.executable, "-m", "pip", "wheel", "--no-index",
                        "--no-build-isolation", "--no-cache-dir", "--no-deps", "-w", str(dist), str(sdist)],
                       check=True, cwd=work, env=env)
        wheel, = dist.glob("*.whl")
        inspect_wheel(wheel)
        out.mkdir(parents=True, exist_ok=False)
        with (out / "SHA256SUMS").open("x", encoding="ascii") as sums:
            for item in sorted(dist.iterdir()):
                data = item.read_bytes()
                (out / item.name).write_bytes(data)
                print(hashlib.sha256(data).hexdigest(), item.name, sep="  ", file=sums)


if __name__ == "__main__":
    main()
