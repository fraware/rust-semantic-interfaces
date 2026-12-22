"""Replay the comparison and score projections against registered control behavior."""
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from compatkit.direct import GROUPS, compare, read

FOLDER = ROOT/"evidence/p22"


def require(ok, label):
    if not ok:
        raise ValueError(label)


def ablate(before, after):
    """Omission occurs AFTER registration. Unknowns and collisions never score as stable."""
    result = {}
    for omit in (None, *GROUPS):
        counts = Counter()
        for method in ("stamp", "identify"):
            left, right = read(before, method), read(after, method)
            events, edits = compare(left, right, "preserve", omit)
            counts["proposals"] += len(edits)
            for e in events:
                if e["status"] == "unmatched":
                    counts["unpaired"] += max(e["counts"])
                    continue
                counts[e["status"]] += 1
        result[omit or "full"] = dict(counts)
    return result


def check_controls(root):
    for side, sign in (("before", 1), ("after", 2)):
        other = 3-sign
        expected = (f"({sign}, {other}) "*3+"1 2 1 ").encode()
        for phase in ("base", "native", "shared", "compiler"):
            tag = phase+"-"+side
            want = b"(2, 1) (2, 1) (2, 1) 1 2 1 " if phase == "compiler" else expected
            want += b"(4, 4)\n" if phase == "compiler" or (phase == "base" and side == "after") else b"(3, 3)\n"
            for step in ("execute", "repeat"):
                require((root/(tag+"-"+step+".out")).read_bytes() == want, tag)
        rows = read(root/("base-"+side+".tsv"), "stamp")
        require(len(rows) == 9, side)
        for owner in ("swapped", "repeated", "grouped"):
            pair = [r["implementation"] for r in rows if r["owner"] == owner]
            require(pair == ["<"+x+" as Pick>::stamp" for x in ("AB" if sign == 1 else "BA")], owner)
        for owner, dispatch in (("generic", "deferred"), ("dynamic", "virtual")):
            r, = [r for r in rows if r["owner"] == owner]
            require(r["dispatch"] == dispatch and not r["implementation"], owner)
        fixed = read(root/("shared-"+side+".tsv"), "identify")
        require(len(fixed) == 2 and all(r["implementation"] == "<X as Legacy>::identify" for r in fixed), side)
    require((root/"shared.rs").read_bytes() == (root/"native.rs").read_bytes(), "edit extent")
    scores = ablate(root/"base-before.tsv", root/"base-after.tsv")
    # Also test each coordinate independently. Match on the surviving coordinates.
    # For editable unexpanded expressions the two location triples are identical.
    # Count coverage by key, never treating a collision as a correct match.
    for field in ("file", "lo", "hi", "origin", "start", "end"):
        counts = Counter()
        for method in ("stamp", "identify"):
            pair = []
            for side in ("before", "after"):
                rows = read(root/("base-"+side+".tsv"), method)
                for r in rows:
                    r[field] = "0" if field not in ("file", "origin") else ""
                pair.append(rows)
            events, _ = compare(*pair, policy="review")
            for e in events:
                if e["status"] == "unmatched":
                    counts["unpaired"] += max(e["counts"])
                else:
                    counts[e["status"]] += 1
                    if e["status"] == "changed" and e["before"]["expanded"] == "false":
                        counts["proposals"] += 1
        scores["drop_"+field] = dict(counts)
    return scores


def library(root):
    case = json.loads((root/"case.json").read_text())
    require((root/"head.out").read_text().strip() == case["rev"], "checkout")
    method = case["method"]
    result = {}
    for path in sorted(root.glob("*-direct.tsv")):
        name = path.stem.removesuffix("-direct")
        rows = read(path, method)
        tests = (root/(name+"-test.out")).read_text()
        result[name] = dict(dispatch=dict(Counter(r["dispatch"] for r in rows)),
                            targets=dict(Counter(r["implementation"] for r in rows)),
                            tests=[s for s in tests.splitlines() if s.startswith("test result:")])
    report = root/"plan/report.json"
    if report.exists():
        events, sites = compare(*(read(root/("base-"+s+"-direct.tsv"), method)
                                  for s in ("before", "after")), policy="preserve")
        saved = json.loads(report.read_text())
        require(json.loads(json.dumps(events)) == saved["events"], method)
        result["comparison"] = dict(Counter(e["status"] for e in events))
        result["sites"] = len(sites)
    if case.get("upstream"):
        # Verify the original and both repaired targets using the separately emitted native MIR.
        for label, item in result.items():
            if not isinstance(item, dict) or "targets" not in item:
                continue
            target, = item["targets"]
            require(item["targets"][target] == 1, label)
            lines = (root/(label+".calls")).read_text().splitlines()
            require(len(lines) == 1 and "= "+target+"(" in lines[0], label)
            require(any("ok. 17 passed; 0 failed" in line for line in item["tests"]), label)
        if "shared-before" in result:
            line = b"+    fs2::FileExt::unlock(&file)?;"
            require(line in (root/"native-edit.out").read_bytes() and
                    line in (root/"plan/shared.diff").read_bytes(), "qualification")
            for side in ("before", "after"):
                require(b"E0308" in (root/("value-"+side+"-test.err")).read_bytes(), "failed value form")
                require(result["shared-"+side]["targets"] == result["base-before"]["targets"] ==
                        result["upstream-"+side]["targets"], side)
    return result


def cost(root):
    records = json.loads((root/"commands.json").read_text())
    seconds = Counter()
    failures = []
    for r in records:
        label = r["label"]
        if r["rc"]:
            failures.append([label, r["rc"]])
        if label.endswith(("-components", "-adapter", "-root")) or label == "parser":
            group = "observer_setup"
        elif label.startswith("base-") and label.endswith("-direct") or label == "review":
            group = "direct_analysis"
        elif label.startswith("base-") and label.endswith("-native"):
            group = "native_analysis"
        elif label.startswith(("upstream-", "get-fix", "native-edit", "apply-native", "undo-native")):
            group = "cross_check" if label.endswith("-direct") else "native_validation"
        elif label.startswith(("apply-", "value-", "shared-", "mutable-", "undo-")):
            group = "cross_check" if label.endswith("-native") else "direct_validation"
        else:
            group = "common"
        seconds[group] += r["seconds"]
    return dict(seconds={k: round(v, 4) for k,v in seconds.items()}, nonzero=failures)


def probes(root, intermediate):
    data = {}
    for method in ("is_multiple_of", "unlock"):
        key = method+"-"
        report = json.loads((root/method/"report.json").read_text())
        data[method] = [e["status"] for e in report["events"]]
        for side in ("before", "after"):
            prefix = key+"base-"+side
            want_trait = intermediate and method == "unlock" and side == "before"
            for step in ("run", "observed"):
                require((root/(prefix+"-"+step+".err")).read_bytes() ==
                        (b"TRAIT\n" if want_trait else b""), prefix)
                require((root/(key+"prepared-"+side+"-"+step+".err")).read_bytes() == b"TRAIT\n", key)
            obs, = read(root/(prefix+".tsv"), method)
            require(("as Legacy>" in obs["implementation"]) == want_trait, prefix)
        if intermediate and method == "unlock":
            require((root/"unlock-prepared.rs").read_bytes() == (root/"unlock-shared.rs").read_bytes(), key)
            for side in ("before", "after"):
                require((root/("unlock-shared-"+side+"-run.err")).read_bytes() == b"TRAIT\n", side)
    for side, values in (("before", "(1, 2)"), ("after", "(2, 1)")):
        require((root/("shared-"+side+"-run.out")).read_text().startswith(values), side)
    return data


def stress(root):
    result = {}
    for side, oracle in (("before", "1 1"), ("after", "2 2")):
        for step in ("execute", "repeat"):
            require((root/("base-"+side+"-"+step+".out")).read_text().strip() == oracle, side)
    for method in ("explicit", "inherited"):
        pair = [read(root/("base-"+side+".tsv"), method) for side in ("before", "after")]
        require(pair[0][0]["receiver"] == pair[1][0]["receiver"], method)
        events, _ = compare(*pair)
        result[method] = events[0]["status"]
    return result


def context(root):
    data = {}
    for case, method in (("stress","inherited"), ("const","width")):
        pair = []
        for side in ("before","after"):
            prefix = case+"-"+side
            want = ("1 1" if side == "before" else "2 2") if case == "stress" else (
                "2 2" if side == "before" else "3 2")
            for step in ("run","repeat"):
                require((root/(prefix+"-"+step+".out")).read_text().strip() == want, case)
            with (root/(prefix+".tsv")).open() as f:
                rows = [r for r in csv.DictReader(f, delimiter="\t") if r["method"] == method]
            pair.append([(r["lo"],r["implementation"],r["context"]) for r in rows])
        require([r[:2] for r in pair[0]] == [r[:2] for r in pair[1]], method)
        changed = [a != b for a,b in zip(*pair)]
        require(changed == ([True] if case == "stress" else [True, False]), method)
        data[method] = changed
    return data


def run():
    manifest = json.loads((FOLDER/"manifest.json").read_text())
    output = {}
    for name, info in manifest.items():
        path = FOLDER/(name+".zip")
        require(hashlib.sha256(path.read_bytes()).hexdigest() == info["sha256"], name)
        with tempfile.TemporaryDirectory() as temp, ZipFile(path) as archive:
            root = Path(temp)
            archive.extractall(root)
            if name.startswith("repositories") or name == "bridge-0":
                result = library(root)
            elif name == "controls-0":
                result = check_controls(root)
            elif name == "stress-0":
                result = stress(root)
            elif name == "context-0":
                result = context(root)
            elif name in ("probes-0","bridge-1"):
                result = probes(root, name == "bridge-1")
            else:
                raise ValueError(name)
            output[name] = dict(result=result)
            if (root/"case.json").exists():
                output[name].update(cost(root))
    return output


if __name__ == "__main__":
    data = run()
    require(len(data) == 9, "missing archive")
    require(data == json.loads((FOLDER/"results.json").read_text()), "summary drift")
    print("P22 verified", len(data), "archives")
