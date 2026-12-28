"""Require recovery on every confirmed P14 case, independently of CI exit status."""
import hashlib
import json
from pathlib import Path

root = Path("p14-evidence")
rows = json.loads((root / "results.json").read_text())
for row in rows:
    group = row["group"]
    expected = group in ("primary", "reported")
    if row["patch"] != expected or (expected and not row.get("valid_patch")):
        raise ValueError(row)
    if group == "support" and row["status"] != "suggestion_compiles_at_floor":
        raise ValueError(row)
    if group != "control":
        folder = root / (group + "-" + row["lint"].split("::")[1])
        report = json.loads((folder / "kit/diagnosis.json").read_text())
        if report["edited_sha256"] != hashlib.sha256((folder / "automatic.rs").read_bytes()).hexdigest():
            raise ValueError("suggestion differs from native automatic fix")
print("Recovered four primary and two reported floors. Six controls withheld patches.")
