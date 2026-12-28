"""Build a deterministic source snapshot with no Git history or research data."""
import argparse
import hashlib
from pathlib import Path
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
MODULES = "__init__ __main__ audit behavior binding cli diagnose observations resolution runner schema"
FILES = {
    "CITATION.cff": "release/CITATION.cff",
    "ci/check.sh": "release/ci.sh",
    ".github/workflows/ci.yml": "release/ci.yml",
    "LICENSE": "release/LICENSE",
    "README.md": "release/README.md",
    "pyproject.toml": "release/pyproject.toml",
    **{f"compatkit/{name}.py": f"compatkit/{name}.py" for name in MODULES.split()},
}
for name in ("examples/smoke.json", "examples/pinned-nightlies.json", "examples/probe.py",
             "examples/fixtures/trait_dispatch.rs", "tests/__init__.py",
             "tests/test_runner.py", "tests/test_schema.py", "tests/test_audit.py"):
    FILES[f"compatkit/{name}"] = f"compatkit/{name}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    payload = {}
    for dest, name in sorted(FILES.items()):
        source = ROOT / name
        if source.resolve(strict=True) != source or not source.is_file():
            raise ValueError(f"Expected regular file at {name}")
        payload[dest] = source.read_bytes()
    with ZipFile(args.output, "x") as archive:
        for name, data in payload.items():
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data)
    print(hashlib.sha256(args.output.read_bytes()).hexdigest(), args.output)


if __name__ == "__main__":
    main()
