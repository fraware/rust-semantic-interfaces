"""Recompute P21 observations and itemized costs from preserved CI archives."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "evidence/p21"


def need(ok, what):
    if not ok:
        raise ValueError(what)


def group(label):
    if label.startswith("native"):
        return "native"
    if label.startswith("migration"):
        return "migration"
    if label.startswith("slot-"):
        return "inferred"
    if label.startswith(("value-", "shared-", "mutable-")):
        return "trials"
    if label.startswith("base-test"):
        return "suites"
    if label.startswith("clippy"):
        return "clippy"
    if label.startswith("base-mir"):
        return "mir"
    if label.startswith("plan"):
        return "policies"
    if label == "install-parser":
        return "parser"
    return "setup"


def nested(z, side):
    with ZipFile(EVIDENCE/"bundled-0.zip") as original:
        case = json.loads(original.read("ledger.json"))["case"]
        need(z.read("head.out") == original.read("head.out"), "source")
        need(z.read("Cargo.lock") == original.read("Cargo.lock"), "dependencies")
        need(z.read("repair.diff") == original.read("slot-shared.diff"), "edit")
    need("release: "+case[side] in z.read("identity.out").decode().splitlines(), side)
    steps = json.loads(z.read("timing.json"))
    need(all(s["rc"] == 0 for s in steps), side)
    need(b"test result: ok. 606 passed; 0 failed" in z.read("tests.out"), side)
    line, = json.loads(z.read("calls.json"))
    need("= <std::fs::File as fs2::FileExt>::unlock(" in line, side)
    need(b"+    if let Err(e) = fs2::FileExt::unlock(&lock_file) {" in z.read("diff.out"), side)
    return dict(total=round(sum(s["seconds"] for s in steps), 3), tests=606, validated=["slot-shared"])


def audit(z, name):
    if name.startswith("nested-"):
        return nested(z, name.split("-")[1])
    record = json.loads(z.read("ledger.json"))
    case = record["case"]
    batch, index = name.split("-")
    registered = json.loads(Path(__file__).with_name(batch+".json").read_text())[int(index)]
    need(case == registered, name)
    if "rev" in case:
        need(z.read("head.out").decode().strip() == case["rev"], name)
    charges = defaultdict(float)
    commands = {}
    counts = {}
    for c in record["commands"]:
        label = c["label"]
        need(label not in commands and c["seconds"] >= 0, label)
        commands[label] = c["rc"]
        charges[group(label)] += c["seconds"]
        out = z.read(label+".out")
        z.read(label+".err")
        if "-test-" in label:
            match = re.search(rb"test result: ok\. (\d+) passed; 0 failed", out)
            counts[label] = int(match[1]) if match and not c["rc"] else None
    for side in ("old", "new"):
        need("release: "+case[side] in z.read("identity-"+side+".out").decode().splitlines(), side)
    charges["inferred"] += record.get("infer_seconds", 0)

    def targets(label):
        if commands[label]:
            return None
        lines = z.read(label+".mir").decode().splitlines()
        # Independent check on the specific simple dispatch forms in this corpus.
        pattern = re.compile(r"^\s*_\d+ = (.*?)::"+case["method"]+r"(?:::<[^()]*>)?\(.*\) -> ")
        return sorted(m[1] for line in lines if (m := pattern.match(line)))

    old, new = (targets("base-mir-"+s) for s in ("old", "new"))
    if "plan" in record:
        need(record["old"] == old and record["new"] == new, name)
        for policy in ("review", "preserve", "migrate"):
            plan = json.loads(z.read(policy+"/plan.json"))
            if policy != "preserve":
                need(not plan["patches"], policy)
            for form, digest in plan["patches"].items():
                need(hashlib.sha256(z.read(policy+"/"+form+".patch")).hexdigest() == digest, form)
    valid = []
    for mode, attempt in record["attempts"].items():
        if mode in ("shared", "mutable", "value"):
            need(z.read(mode+".diff") == z.read("preserve/"+mode+".patch"), mode)
        if "targets" in attempt:
            observed = {s: targets(mode+"-mir-"+s) for s in ("old", "new")}
            need(observed == attempt["targets"], mode)
            passed = bool(old) and all(v == old for v in observed.values()) and all(
                counts.get(mode+"-test-"+s) for s in ("old", "new"))
            need(bool(passed) == attempt["validated"], mode)
            if passed:
                valid.append(mode)
    if "migration_targets" in record:
        need(targets("migration-mir-new") == record["migration_targets"], name)
    return dict(status=record.get("status", "interrupted"), old=old, new=new, counts=counts,
                plan=record.get("plan", {}).get("decision"), validated=valid,
                seconds={k: round(v, 3) for k, v in charges.items()}, total=round(sum(charges.values()), 3))


def results():
    manifest = json.loads((EVIDENCE / "manifest.json").read_text())
    rows = {}
    for name, info in manifest.items():
        path = EVIDENCE / (name+".zip")
        need(hashlib.sha256(path.read_bytes()).hexdigest() == info["sha256"], name)
        with ZipFile(path) as z:
            need(z.testzip() is None, name)
            rows[name] = audit(z, name)
    return rows

if __name__ == "__main__":
    rows = results()
    expected = json.loads((EVIDENCE/"results.json").read_text())
    need(rows == expected, "recomputed results disagree")
    need(rows["retest-0"]["validated"] == ["shared"], "syntax")
    for key in ("retest-1", "retest-2"):
        need(rows[key]["validated"] == ["native"] and rows[key]["plan"] == "review", key)
    need(rows["retest-3"]["status"] == "missing_baseline", "dependency block")
    need(rows["retest-4"]["old"] == rows["retest-4"]["new"] and
         not rows["retest-4"]["validated"], "unchanged")
    need(rows["identity-0"]["validated"] == ["native", "slot-shared"], "inference")
    with ZipFile(EVIDENCE/"identity-1.zip") as z:
        need(b"requires rustc 1.89" in z.read("migration-test-old.err"), "MSRV")
        need(json.loads(z.read("ledger.json"))["migration_targets"] == ["File"], "migration")
    with ZipFile(EVIDENCE/"retest-2.zip") as z:
        need(b"clippy::incompatible_msrv" in z.read("clippy-new.out"), "Clippy")
        need(b"syntax `unlock(...)`" in z.read("base-mir-old.out"), "missing qualification")
    need(rows["integer-0"]["validated"] == ["native", "slot-shared"], "integer recovery")
    for key, n in (("integer-0", 5), ("identity-0", 65)):
        for mode in ("native", "slot-shared"):
            need(all(rows[key]["counts"][mode+"-test-"+s] == n for s in ("old", "new")), key)
    need(len(rows) == 15 and rows["bundled-0"]["validated"] == ["native"], "coverage")
    for side in ("old", "new"):
        need(rows["nested-"+side]["validated"] == ["slot-shared"], side)
    print("P21 verified", len(rows), "archives")
