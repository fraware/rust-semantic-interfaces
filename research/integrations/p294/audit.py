"""Re-score the pinned shadow experiment from archived observations, offline."""
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile
from history import REV, FULL, OTHER

DATA = Path(__file__).resolve().parents[2]/"evidence/p294"
PARENT = "d47034526b31408ee606f2a13555f866606e6559"
GROUP = "reference_scale_keeps_the_retail_grouping"
PROBE = "dependency_control"
FAILURES = dict(base=0, neutral=0, regroup=1, flag=1, default=2, unrelated=0)


def require(ok, label):
    if not ok:
        raise ValueError(label)


class Logs:
    def __init__(self, name, pin):
        path = DATA/(name+".zip")
        require(hashlib.sha256(path.read_bytes()).hexdigest() == pin["archive"], name)
        self.z = zipfile.ZipFile(path)
        require(len(self.z.namelist()) == len(set(self.z.namelist())), "duplicate archive member")
        rows = json.loads(self.read("commands.json"))
        self.cmd = {r["tag"]: r for r in rows}
        require(len(self.cmd) == len(rows), "duplicate command")
        for label, rev in (("after", REV), ("before", PARENT)):
            require(self.read(label+"-head.out").strip() == rev, label)
        for tag, row in self.cmd.items():
            if row["args"][0] in ("git", "rustc"):
                require(row["rc"] == 0, tag)

    def read(self, name):
        return self.z.read(name).decode()

    def native(self, tag, count, failed=0):
        require(self.cmd[tag]["rc"] == (101 if failed else 0), tag)
        out = self.read(tag+".out")
        status = "FAILED" if failed else "ok"
        require(f"test result: {status}. {count-failed} passed; {failed} failed; 0 ignored;" in out, tag)
        return out


def history(native, kani):
    for rev in ("before", "after"):
        native.native(rev+"-base", 10)
        tag = rev+"-regroup"
        require(native.read(tag+".rs.sha256") == kani.read(tag+".rs.sha256"), tag)
        out = native.native(tag, 10, int(rev == "after"))
        if rev == "after":
            require(GROUP+" ... FAILED" in out and "left: 1051795548" in out
                    and "right: 1051795549" in out, tag)
        short = tag+"-other"
        proof = kani.read(short+".out")
        require(kani.cmd[short]["rc"] == 0 and "Checking harness proofs::"+OTHER in proof
                and "VERIFICATION:- SUCCESSFUL" in proof and "1 of 1 cover" in proof, short)
    tag = "after-regroup-whole"
    proof = kani.read(tag+".out")
    require(kani.cmd[tag]["rc"] == 1 and "VERIFICATION:- FAILED" in proof
            and "Checking harness proofs::"+FULL in proof and "2 of 2 cover" in proof
            and "Failed Checks: assertion failed: same(retail_placed_reference_scale" in proof
            and "Failed Checks: NaN on multiplication" in proof, tag)


def trace(log, sites):
    values = {key: bytearray() for key in sites}
    for line in log.splitlines():
        if line.startswith("SITE "):
            _, key, value = line.split()
            require(key in sites and value in ("true", "false"), line)
            values[key].append(value == "true")
    counts = {"every_stored_percent_is_close_to_its_exact_value_and_monotonic": 65536,
              "npc_scale_table": 12, "stored_percent_table": 5}
    for key, vector in values.items():
        name = key.split("/")[0]
        if name != PROBE:
            require(len(vector) == counts.get(name, 1), "incomplete trace "+key)
    require(sum(len(v) for k,v in values.items() if k.startswith(PROBE+"/")) == 1, "probe reach")
    return values


def cone(site):
    return set(site["data"]) | set(site["control"])


def interventions(log, records):
    base = records["base"]["graph"]
    sites = {k:v for k,v in base["sites"].items() if v["native"]}
    require("NPC_FORM_TYPE" in base["sites"][OTHER+"/1"]["control"], "assumption")
    require("placed_reference_scale" in base["sites"][FULL+"/1"]["data"], "whole")
    require("sex_index" in sites[PROBE+"/1"]["control"] and
            "sex_index" not in sites[PROBE+"/1"]["data"], "guard")
    results = {}
    for mode, failed in FAILURES.items():
        plain = log.native(mode+"-plain", 8, failed)
        raw = log.native(mode+"-trace", 8)
        series = trace(raw, sites)
        failing = {k.split("/")[0] for k,v in series.items() if 0 in v}
        require(len(failing) == failed and all(k+" ... FAILED" in plain for k in failing), mode)
        if mode == "base":
            baseline = series
            require("EXTRA 1\n" in raw, "probe")
            continue
        if mode == "unrelated":
            require("EXTRA -1\n" in raw, "changed unused return")
        graph = records[mode]["graph"]
        require(graph["sites"].keys() == base["sites"].keys(), "site mismatch")
        require(graph["hashes"].keys() == base["hashes"].keys(), "item mismatch")
        changed = [k for k,h in base["hashes"].items() if graph["hashes"][k] != h]
        require(len(changed) == 1, mode)
        predicted = sorted(k for k,v in sites.items() if changed[0] in cone(v))
        observed = sorted(k for k in sites if series[k] != baseline[k])
        require(set(observed) <= set(predicted), "missed change "+mode)
        if mode == "regroup":
            require(observed == [GROUP+"/3"], mode)
        if mode == "flag":
            require({PROBE+"/1", PROBE+"/2"} <= set(observed), mode)
        if mode in ("neutral", "unrelated"):
            require(not observed, mode)
        results[mode] = dict(item=changed[0], predicted=predicted, observed=observed)
    return dict(native_sites=len(sites)-2, proof_sites=len(base["sites"])-len(sites),
                interventions=results)


def fingerprint(record, key):
    unit = record["units"][key]
    graph = record["graph"]
    sites = [v for k,v in graph["sites"].items() if k.startswith(key+"/") and v["native"]]
    require(sites and re.fullmatch("[0-9a-f]{64}", unit["binary"]), key)
    deps = set().union(*(cone(s) for s in sites))
    return (unit["source"], [(s["data"],s["control"]) for s in sites],
            {k:graph["hashes"][k] for k in deps})


def shadow(log, records):
    result = {}
    for module, count in (("scale",7), ("placement",3)):
        old, new = (records[r+"-"+module] for r in ("before","after"))
        require(len(old["units"]) == count and old["units"].keys() == new["units"].keys(), module)
        candidates, identical = [], []
        for key in sorted(old["units"]):
            a, b = "before-"+key, "after-"+key
            require(log.cmd[a+"-build"]["args"] == log.cmd[b+"-build"]["args"], key)
            for tag in (a,b):
                require(log.cmd[tag]["args"] == ["./unit","--exact","tests::"+key], tag)
                require("tests::"+key+" ... ok" in log.native(tag,1), tag)
            if fingerprint(old,key) == fingerprint(new,key):
                candidates.append(key)
                if old["units"][key]["binary"] == new["units"][key]["binary"]:
                    identical.append(key)
        result[module] = dict(candidates=candidates, identical=identical)
    return result


def score():
    manifests = json.loads((DATA/"manifest.json").read_text())
    native, kani, impact = [Logs(k,manifests[k]) for k in ("native","kani","impact")]
    history(native, kani)
    for rev in ("before","after"):
        for module in ("scale","placement"):
            path = rev+"-"+module+".rs.sha256"
            require(native.read(path) == impact.read(path), path)
    require(impact.read("before-placement.rs.sha256") == impact.read("after-placement.rs.sha256"),
            "placement source changed")
    require(impact.read("before-scale.rs.sha256") != impact.read("after-scale.rs.sha256"),
            "scale source unchanged")
    records = json.loads(impact.read("impact.json"))
    result = interventions(impact,records)
    result["shadow"] = shadow(impact, records)
    for label,log,exe in (("isolated",impact,"./unit"),("suite",native,"./suite")):
        for stage, suffix in (("build","-build"),("execution","")):
            tags = ["after-base"] if label=="suite" else [
                k for k,r in impact.cmd.items() if k.startswith("after-") and r["args"][0]==exe]
            result[label+"_"+stage+"_ms"] = round(sum(log.cmd[t+suffix]["seconds"] for t in tags)*1000,3)
    return result


if __name__ == "__main__":
    result = score()
    if sys.argv[1:] == ["--print"]:
        print(json.dumps(result, indent=2))
    else:
        require(json.loads((DATA/"results.json").read_text()) == result, "score mismatch")
        print("P29.4 evidence agrees")
