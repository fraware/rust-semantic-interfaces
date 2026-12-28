"""Run one predeclared development checkout on a disposable CI runner."""
import collections
import json
from pathlib import Path
import sys
import tempfile

from bind import discover
from domains import emit_structured
from observe import execute
from runner import Trial, OUT

if __name__ == "__main__":
    case = json.loads((Path(__file__).resolve().parents[1]/"p29/development.json").read_text())[sys.argv[1]]
    with tempfile.TemporaryDirectory() as tmp:
        trial = Trial(Path(tmp), case["repo"], case["commit"], single=True)
        trial.call("prepared", "git", "diff", "--binary", "--")
        trial.call("sources", "git", "diff", "--exit-code", "--", ".", ":(exclude)Cargo.lock", check=True)
        inventory = list(discover(trial.base, fallback=emit_structured))
        entries = [e for e, _ in inventory]
        (OUT/"inventory.json").write_text(json.dumps(entries, indent=2))
        print("P29", len(entries), collections.Counter(e.get("package") for e in entries))
        delta = [(e,t) for e,t in inventory if "shapes" in e and t]
        for entry, test in delta:
            if test:
                print("READY", entry["package"], entry["harness"])
        print("unresolved", collections.Counter(e["unresolved"] for e in entries if "unresolved" in e).most_common(10))
        (OUT/"observations.json").write_text("{}")
        execute(trial, delta, retry=False)
