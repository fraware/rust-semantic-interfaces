"""Cross-check raw transfer evidence. No imports from the kit or collector."""
import hashlib
import json
from pathlib import Path
import sys


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def lines(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def inspect(root):
    plan = json.loads((root / "cases.json").read_text())
    require(plan == json.loads(Path(__file__).with_name("cases.json").read_text()), "case drift")
    rows = json.loads((root / "results.json").read_text())
    todo = {(g, c["lint"], "1.69.0" if g == "primary" else c["support"])
            for c in plan["cases"] for g in ("primary", "support")}
    for r in rows:
        key = r["group"], r["lint"], r["floor"]
        todo.remove(key)
        folder = root / (key[0] + "-" + key[1].split("::")[1])
        commands = lines(folder / "commands.jsonl")
        exits = {c["label"]: c["exit"] for c in commands}
        require(len(exits) == len(commands) and exits["kit"] == r["exit"], key)
        for label in ("original-new", "original-old", "edit-check", "automatic-check"):
            stream = lines(folder / (label + ".stdout"))
            success, = [e["success"] for e in stream if e["reason"] == "build-finished"]
            require(success is (exits[label] == 0), (key, label))
        stream = lines(folder / "original-new.stdout")
        hits = {(s["file_name"], s["line_start"], s["column_start"])
                for e in stream if e["reason"] == "compiler-message"
                and (e["message"].get("code") or {}).get("code") == r["lint"]
                and e["message"]["level"] == "error"
                for s in e["message"]["spans"] if s["is_primary"]}
        require(hits == {tuple(s[1:]) for s in r["original"]["after"] if s[0] == r["lint"]}, key)
        kit = folder / "kit"
        d = json.loads((kit / "diagnosis.json").read_text())
        require(d["status"] == r["status"] and (kit / "candidate.patch").exists()
                == r["patch"] == (r["exit"] == 0), key)
        if key[0] == "support":
            require(not r["patch"] and exits["edit-check"] == 0, key)
        if r["patch"]:
            require(r["valid_patch"] and hits == {(d["file"], d["line"], d["column"])}, key)
            require(exits["original-new"] == exits["edit-check"] == 101, key)
            for label in ("apply", "verified-low", "verified-high", "verified-old", "verified-new"):
                require(exits[label] == 0, (key, label))
        for label in ("automatic-tests", "edit-tests"):
            raw = (folder / (label + ".stdout")).read_text()
            passed = r["auto_tests" if label == "automatic-tests" else "reference_tests"]
            require(exits[label] == (0 if passed else 101), key)
            require(("1 passed; 0 failed" if passed else "0 passed; 1 failed") in raw, key)
            if r['lint'] == "clippy::manual_dangling_ptr":
                require("left: 2" in raw and "right: 1" in raw, "resource ID control")
        for cmd in d["commands"].values():
            for channel in ("stdout", "stderr"):
                require(hashlib.sha256((kit / cmd[channel]).read_bytes()).hexdigest()
                        == cmd[channel + "_sha256"], key)
        if "edits" in d:
            data = (folder / "input" / d["file"]).read_bytes()
            for start, end, text in reversed(d["edits"]):
                data = data[:start] + text.encode() + data[end:]
            require(hashlib.sha256(data).hexdigest() == d["edited_sha256"], key)
            require((data == (folder / "automatic.rs").read_bytes()) == r["same_as_kit"], key)
    require(not todo and len(rows) == 8, todo)
    print("All eight frozen transfer records reconciled.")


if __name__ == "__main__":
    inspect(Path(sys.argv[1]))
