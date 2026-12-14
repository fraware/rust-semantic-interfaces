"""Extract the two unmodified Kani helpers from an exact, verified upstream file."""
import pathlib
import subprocess
import sys

path, output = map(pathlib.Path, sys.argv[1:])
expected = "6ba5c807d586e853891ffd2e1df2332e702c8085"
actual = subprocess.check_output(["git", "hash-object", str(path)], text=True).strip()
if actual != expected:
    raise SystemExit(f"Kani source blob mismatch: {actual}")
source = path.read_text(encoding="utf-8")
parts = []
for start in ("fn args_mention_param(", "fn body_has_generic_const_block<"):
    if source.count("\n" + start) != 1:
        raise SystemExit(f"missing or ambiguous anchor {start}")
    i = source.index("\n" + start) + 1
    # Both pinned functions end at an unindented closing brace; nested blocks
    # have nonzero indentation. Preserve the function text byte for byte.
    j = source.index("\n}", i) + 2
    parts.append(source[i:j])
output.write_text("// Copyright Kani Contributors\n// SPDX-License-Identifier: Apache-2.0 OR MIT\n" +
                  "// Extracted verbatim from pinned codegen_units.rs.\n" +
                  "\n\n".join(parts) + "\n", encoding="utf-8")
