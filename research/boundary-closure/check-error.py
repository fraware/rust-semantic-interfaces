"""Check the upstream const-evaluation negative control in all three arms."""
from pathlib import Path
import json
import re
import sys

def main(out):
    expected = (out / "expected.txt").read_text().splitlines()
    if expected != ["error[E0080]: values of the type `[u8; usize::MAX]` are too big for the target architecture",
                    "Found 1 compilation errors."]:
        raise ValueError("unexpected upstream fixture expectations")
    report = {}
    for arm in ("stock", "patched-original", "patched-migrated"):
        text = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", (out / f"{arm}-verification.log").read_text())
        if (out / f"{arm}-exit.txt").read_text().strip() != "1":
            raise ValueError(arm + ": expected upstream exit 1")
        if re.search(r"panicked at|internal compiler error|Kani unexpectedly panicked", text, re.I):
            raise ValueError(arm + ": panic or ICE")
        for line in expected:
            if text.count(line) != 1:
                raise ValueError(arm + ": missing or duplicated diagnostic " + line)
        codes = re.findall(r"^error\[(E\d+)\]:", text, re.M)
        if codes != ["E0080"]:
            raise ValueError(arm + ": unexpected error codes " + repr(codes))
        report[arm] = {"exit": 1, "diagnostics": expected, "codes": codes}
    (out / "comparison.json").write_text(json.dumps(report, indent=2) + "\n")
    print("A3: all three arms report the pinned E0080 diagnostic without panic")

if __name__ == "__main__":
    main(Path(sys.argv[1]))
