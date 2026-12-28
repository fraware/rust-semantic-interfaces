"""Offline cross-check of P28 observations. Never extract or execute an archive."""
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "evidence/p28"
ERRORS = {
    "external-hiroz": "need a statement assertion and one to three typed inputs",
    "external-hadris": "unparsed Rust",
    "diagnostic-hadris": "invalid target",
}
BASELINES = {"external-felis", "external-mudcrab", "diagnostic-hiroz", "diagnostic-hadris"}
HISTORY = {"history-format", "history-proof"}
CHALLENGES = {
    "calibration-codec", "calibration-key", "candidate-codec", "external-felis",
    "external-mudcrab", "width-hadris", "guided-hadris", "guided-hiroz", "diagnostic-hiroz",
}
CASES = HISTORY | CHALLENGES | set(ERRORS) | {"borrow-hadris"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def observation(out, err, rc):
    """Distinguish a reproduced assertion failure from any other cargo failure."""
    lines = [s for s in out.splitlines() if s.startswith("P28 ")]
    require(len(lines) == 1, "missing or ambiguous observation")
    match = re.fullmatch(r"P28 (completed|witness (.+) active (\d+) count) (\d+) hits (\[.*\])", lines[0])
    require(match, "unexpected observation")
    _, witness, active, count, hits = match.groups()
    hits = json.loads(hits)
    require(isinstance(hits, list) and hits and all(type(n) is int and n >= 0 for n in hits),
            "invalid assertion counts")
    result = {"trials": int(count), "hits": hits}
    if witness:
        require(rc == 101 and "test result: FAILED. 0 passed; 1 failed;" in out
                and "assertion `left == right` failed\n  left: 19\n right: 18\n" in err
                and active == "1" and hits[0] > 0, "unconfirmed codec panic")
        result["witness"] = witness
    else:
        require(rc == 0 and "test result: ok. 1 passed; 0 failed;" in out, "challenge failed")
    return result


def history(name, read, commands):
    records = json.loads(read("history.json"))
    a, b = records["before"], records["after"]
    reuse = name == "history-proof"
    for field in ("binary", "identity"):
        require((a[field] == b[field]) == reuse, "identity mismatch")
    require(b["reuse"] is reuse and not a["reuse"], "unexpected reuse decision")
    result = {"reuse": reuse}
    for side in ("before", "after"):
        entry = records[side]
        require(entry["revision"] == read(side+"-head.out").strip(), "wrong checkout")
        label = side+"-test"
        obs = observation(read(label+".out"), read(label+".err"), commands[label]["rc"])
        require(obs == {"trials": 256, "hits": [48]*3}, "anchor divergence")
        codec = entry["codec"]
        result[side] = [codec["fixed"], codec["length"]]
    result["build_seconds"] = commands["after-build"]["seconds"]
    result["test_seconds"] = commands["after-test"]["seconds"]
    return result


def inspect(name, info, archive, targets):
    def read(path):
        return archive.read(path).decode()

    require(len(archive.namelist()) == len(set(archive.namelist())), "duplicate member")
    rows = json.loads(read("commands.json"))
    commands = {c["label"]: c for c in rows}
    require(len(rows) == len(commands), "duplicate command")
    failures = {k: v["rc"] for k, v in commands.items() if v["rc"]}
    expected = {"calibration-codec": {"expanded": 101, "repeat": 101},
                "borrow-hadris": {"fixed": 101, "repeat": 101}}
    require(failures == expected.get(name, {}), "unexpected command status")
    require(info["conclusion"] == ("failure" if name in ERRORS else "success"), "job status")
    if name in HISTORY:
        return history(name, read, commands)
    target = targets[name.split("-")[1]]
    require(read("origin-head.out").strip() == target["commit"], "source revision")
    result = {}
    if name in BASELINES:
        kani = read("kani.out")
        require(commands["kani"]["rc"] == 0 and "::"+target["harness"]+"..." in kani
                and "Complete - 1 successfully verified harnesses, 0 failures, 1 total." in kani,
                "Kani result")
        results = re.findall(r"test result: ok\. (\d+) passed; 0 failed; (\d+) ignored;", read("suite.out"))
        require(commands["suite"]["rc"] == 0 and len(results) == 1, "suite result")
        result["suite_passed_ignored"] = list(map(int, results[0]))
    if name in ERRORS:
        require(info["error"][-1].endswith("ValueError: "+ERRORS[name])
                and "fixed" not in commands, "missing failure evidence")
        return dict(result, unresolved=ERRORS[name])
    spec = json.loads(read("spec.json"))
    additions = b"".join(line[1:] for line in archive.read("patch.out").splitlines(True)
                         if line.startswith(b"+") and not line.startswith(b"+++ "))
    require(spec["name"] == target["harness"] and digest(additions) == spec["generated"],
            "generated program mismatch")
    result["program"] = spec["generated"]
    if name == "borrow-hadris":
        for tag in ("fixed", "repeat"):
            require("error[E0308]" in read(tag+".err") and "expected an array with a size of 32"
                    in read(tag+".err"), "missing width error")
        return dict(result, unresolved="compile error E0308")
    if name == "candidate-codec":
        require("+        2 if payload.is_empty() => Op::Delete," in read("candidate.out"), "patch")
    tags = ["fixed"]
    if name.startswith(("external-", "calibration-", "candidate-")):
        tags.append("expanded")
    for tag in tags + ["repeat"]:
        obs = observation(read(tag+".out"), read(tag+".err"), commands[tag]["rc"])
        require(len(obs["hits"]) == len(spec["assertions"]), "site count")
        result[tag] = obs
    require(result.pop("repeat") == result[tags[-1]], "nonrepeating outcome")
    return result


def audit(root=DATA):
    manifest = json.loads((root/"manifest.json").read_text())
    require(set(manifest) == CASES == {p.stem for p in root.glob("*.zip")}, "archive inventory")
    require(len({v["id"] for v in manifest.values()}) == len(CASES), "duplicate artifact")
    targets = {}
    for group in ("external", "calibration"):
        targets.update(json.loads((HERE/(group+".json")).read_text()))
    results = {}
    for name, info in sorted(manifest.items()):
        path = root/(name+".zip")
        require(digest(path.read_bytes()) == info["sha256"], name+" digest")
        with zipfile.ZipFile(path) as archive:
            results[name] = inspect(name, info, archive, targets)
    original, candidate = results["calibration-codec"], results["candidate-codec"]
    require(original["program"] == candidate["program"] and original["fixed"] == candidate["fixed"],
            "unmatched codec comparison")
    return results


if __name__ == "__main__":
    actual = audit()
    if sys.argv[1:] == ["--print"]:
        print(json.dumps(actual, indent=2))
    else:
        require(len(sys.argv) == 1 and actual == json.loads((DATA/"results.json").read_text()),
                "results differ from the preserved record")
        print(f"Verified {len(actual)} P28 archives including unresolved attempts.")
