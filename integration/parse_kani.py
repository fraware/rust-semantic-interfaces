"""Parse the eleven fixed test rows, allowing libtest's prefix on the first row."""
import re
import sys
from pathlib import Path

expected = dict(clean="false", direct="true", hidden="true", wrapper="true",
                type_guard="true", nested="true", closure_guard="true", closure_clean="false",
                async_guard="true", async_clean="false", copy_forward="false")
prefix = r"(?:test kani_middle::codegen_units::private_required_constants_integration::e7_required_constants_in_tree \.\.\. )?"
pattern = re.compile(prefix + r"IN_TREE\t([a-z_]+)\t(true|false)")
text = Path(sys.argv[1]).read_text(encoding="utf-8")
rows = []
for line in text.splitlines():
    if "IN_TREE\t" not in line:
        continue
    match = pattern.fullmatch(line)
    if match is None:
        raise SystemExit(f"unexpected test row: {line!r}")
    rows.append(match.groups())
if len(rows) != len(expected) or dict(rows) != expected:
    raise SystemExit(f"unexpected or incomplete test observations: {rows!r}")
if not re.search(r"^test result: ok\. 1 passed; 0 failed;", text, re.MULTILINE):
    raise SystemExit("missing successful libtest result")
Path(sys.argv[2]).write_text("".join(f"IN_TREE\t{name}\t{result}\n" for name,result in rows),encoding="utf-8")
