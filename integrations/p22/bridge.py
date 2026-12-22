"""Exploratory intermediate nightly. Leave both initial endpoints unchanged."""
from pathlib import Path
import tempfile
import json
import sys
import common
import repositories
import probes

common.PINS["before"] = "nightly-2025-05-01"
with tempfile.TemporaryDirectory() as tmp:
    trial = common.Trial(Path(tmp))
    if sys.argv[1] == "0":
        repositories.replay(trial, json.loads((common.HERE/"repositories.json").read_text())[0])
    else:
        probes.evaluate(trial)
