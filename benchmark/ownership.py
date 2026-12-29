"""Check whether an iterator rewrite changes observable ownership without custom Clone."""
import json
from pathlib import Path
import tempfile

from effects import verify, measure, run

LINT = "manual_repeat_n"


def probe(kind, count):
    namespace, ty = {"rc": ("rc", "Rc"), "arc": ("sync", "Arc")}[kind]
    return f"""
    use std::{namespace}::{ty};
    let mut total = 0;
    let mut recovered = 0;
    for item in std::iter::repeat({ty}::new(7)).take({count}) {{
        total += *item;
        if {ty}::try_unwrap(item).is_ok() {{
            recovered += 1;
        }}
    }}
    (total, recovered)""", 7 * count, 0


def main():
    rows = []
    for version in ("1.85.0", "1.91.0", "1.101.0"):
        with tempfile.TemporaryDirectory() as work:
            identity = run(work, "rustc", "+" + version, "-vV")
            identity.check_returncode()
            for kind in ("rc", "arc"):
                for count in (0, 1, 3):
                    root = Path(work) / f"{kind}-{count}"
                    root.mkdir()
                    row = measure(root, version, LINT, probe(kind, count))
                    row.update(kind=kind, count=count, compiler=identity.stdout.split("commit-hash: ")[1].splitlines()[0])
                    rows.append(row)
                    print("OWNERSHIP", json.dumps(row), flush=True)
    verify("OWNERSHIP", rows)


if __name__ == "__main__":
    main()
