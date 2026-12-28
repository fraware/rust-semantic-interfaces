"""Audit P24 evidence without executing any downstream code."""
from pathlib import Path
import hashlib
import json
import re
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from compatkit.discover import affected_tests, compare, packages, read

DATA = ROOT / "evidence/p24"
PINS = {"nightly-2025-05-01":"b45dd71d1824f176fba88f6c40467030a16afa2c",
        "nightly-2025-07-15":"a001497644bc229f1abcc5b2528733386591647f"}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def records(path):
    require("commit-hash: "+PINS[path.name] in (path/"version.out").read_text(), path)
    rows = json.loads((path/"commands.json").read_text())
    events = {r["label"]: r for r in rows}
    require(len(events) == len(rows) and all(r["seconds"] >= 0 for r in rows), path)
    return events


def controls(root):
    paths = [root/("control-"+p)/p for p in PINS]
    outcomes = {}
    for i, path in enumerate(paths):
        log = records(path)
        require(all(r["rc"] == 0 for k,r in log.items() if not k.endswith("-oracle")), path)
        for version in ("v1","v2","v3"):
            for edit in ("original","edited","qualified"):
                name = version+"-"+edit
                passed = version != "v3" and (i == 0 or edit == "qualified")
                require(log[name+"-oracle"]["rc"] == (0 if passed else 101), name)
                require("2 passed; 0 failed" in (path/(name+"-tests.out")).read_text(), name)
                oracle = (path/(name+"-oracle.out")).read_text()
                require(("test obligation ... ok" if passed else "test obligation ... FAILED") in oracle, name)
                if not passed:
                    require("Ok" in oracle and "unwrap_err" in oracle, name)
                outcomes.setdefault(name, []).append(passed)
    for name in outcomes:
        result = compare(*(read(p/(name+".tsv")) for p in paths))
        tests = affected_tests(result,(paths[0]/(name+"-roots.out")).read_text())
        qualified = name.endswith("qualified")
        require(result["groups"].get("target_change",0) == int(not qualified), name)
        require(tests == ([] if qualified else ["obligation","smoke"]), name)
    for path in paths:
        for alt in ("v1-edited","v2-original","v3-original"):
            report = compare(read(path/"v1-original.tsv"), read(path/(alt+".tsv")))
            require(report["groups"] == {"same_family":8, "unknown":3}, alt)
    return outcomes


def registry(root):
    path = root/"registry-releases"/next(iter(PINS))
    require(all(r["rc"] == 0 for r in records(path).values()), path)
    old,new = [packages(path/(v+".lock")) for v in ("old","new")]
    for package,versions in (("fs2",["0.4.2","0.4.3"]),("itertools",["0.13.0","0.14.0"])):
        require([[row[1] for row in lock[package]] for lock in (old,new)] ==
                [[v] for v in versions], package)
    result = {}
    for left,right in (("old-plain","old-edited"), ("old-plain","new-plain"),
                       ("old-plain","new-edited"), ("new-plain","new-edited")):
        report = compare(read(path/(left+".tsv")),read(path/(right+".tsv")),
                         old if left.startswith("old") else new, new if right.startswith("new") else old)
        alerts = sorted(r["method"] for r in report["findings"] if r["status"]=="dependency_review")
        require(alerts == (["join","lock_shared","unlock"] if left[:3]!=right[:3] else []), right)
        require("target_change" not in report["groups"], right)
        result[left+" to "+right] = report["groups"]
    return result


def tests(path, stage, count):
    text = (path/(stage+"-test.out")).read_text()
    passed = re.findall(r"test result: ok\. (\d+) passed; 0 failed; 0 ignored;",text)
    require(sum(map(int,passed)) == count and "test result: FAILED" not in text, path)
    return count


def downstream(root, name, count):
    path = root/("replay-"+name)
    info = json.loads((path/"repo.json").read_text())
    lock = path/"Cargo.lock"
    require(hashlib.sha256(lock.read_bytes()).hexdigest() == info["lock"], name)
    index = packages(lock)
    require(len(index["fs2"]) == 1, name)
    samples = {}
    timings = {}
    native = {}
    for i, pin in enumerate(PINS):
        folder = path/pin
        cmds = records(folder)
        require(all(r["rc"] == 0 for r in cmds.values()), folder)
        for k,r in cmds.items():
            suffix = k.split("-")[-1]
            if suffix in ("test","clippy","native","capture","install","adapter"):
                timings[suffix] = timings.get(suffix,0)+r["seconds"]
        for stage, key in (("parent","parent"),("repair","fix")):
            require((folder/(stage+"-head.out")).read_text().strip()==info[key], stage)
            require(not (folder/(stage+"-status.out")).read_text().strip(), stage)
            tests(folder,stage,count)
            rows = read(folder/(stage+".tsv"))
            samples[stage,i] = rows
            witness, = [r for r in rows if r["name"]=="unlock"]
            redirected = stage=="parent" and i==1
            require(witness["body"].startswith("std/" if redirected else "fs2/"), stage)
            line, = [s for s in (folder/(stage+".mir")).read_text().splitlines() if "::unlock(" in s]
            require(("File::unlock(" if redirected else "as fs2::FileExt>::unlock(") in line, stage)
            lint = []
            for s in (folder/(stage+"-clippy.out")).read_text().splitlines():
                msg = json.loads(s)
                if msg.get("reason")!="compiler-message":
                    continue
                diag = msg["message"]
                if (diag.get("code") or {}).get("code") == "unstable_name_collisions":
                    lint.extend(x["line_start"] for x in diag["spans"] if x["is_primary"])
            require((int(witness["line"]) in lint) == (stage=="parent" and i==0), stage)
            native[pin+"-"+stage] = dict(mir=line.strip(),collision_lines=sorted(set(lint)))
    comparisons = {}
    for label, x, y, expected in (
        ("parent", ("parent",0), ("parent",1), 1),
        ("repair", ("repair",0), ("repair",1), 0),
        ("may_edit", ("parent",0), ("repair",0), 0),
        ("july_edit", ("parent",1), ("repair",1), 1)):
        report = compare(samples[x],samples[y],index,index)
        changed = [r for r in report["findings"] if r["status"]=="target_change"]
        require([r["method"] for r in changed] == ["unlock"]*expected, label)
        comparisons[label] = dict(groups=report["groups"],records=report["records"],changes=changed)
    for stage in ("parent","repair"):
        strict = compare(samples[stage,0],samples[stage,1],index,index,fixed_source=True)
        require([r["method"] for r in strict["findings"] if r["status"]=="target_change"]
                == (["unlock"] if stage=="parent" else []), stage)
        comparisons[stage]["fixed_source_groups"] = strict["groups"]
    return dict(info=info, tests_per_run=count, native=native, comparisons=comparisons,
                seconds={k:round(v,4) for k,v in timings.items()})


def trace(root, repo, n):
    results = {}
    reference = (root/("replay-"+repo)/"Cargo.lock").read_bytes()
    for i,pin in enumerate(PINS):
        path = root/("trace-"+repo+"_"+pin[-5:])/pin
        cmds = records(path)
        require(cmds["instrument"]["rc"] == 1 and
                "provider.trace" in (path/"instrument.out").read_text(), path)
        for stage in ("parent","repair"):
            require(cmds[stage+"-test"]["rc"] == 0, path)
            tests(path,stage,n)
            require("site.trace" in (path/(stage+"-edit.out")).read_text(), stage)
            require((path/(stage+".lock")).read_bytes() == reference, stage)
            original = packages(path/(stage+".lock"))
            patched = packages(path/(stage+"-patched.lock"))
            require(patched.pop("fs2") == {("local","0.4.3","")}, path)
            del original["fs2"]
            require(original==patched, "other dependency drift")
            counts = {}
            for key in ("site","provider"):
                markers = (path/(stage+"-"+key+".txt")).read_text()
                require(re.fullmatch("x*\\n",markers), key)
                counts[key] = markers.count("x")
            require(counts["site"] > 0 and counts["provider"] ==
                    (0 if i and stage=="parent" else counts["site"]), path)
            results[pin+"-"+stage] = counts
    return results


def audit(root):
    manifest = json.loads((DATA/"manifest.json").read_text())
    require(set(manifest) == {p.stem for p in DATA.glob("*.zip")}, "inventory")
    for name, info in manifest.items():
        path = DATA/(name+".zip")
        require(hashlib.sha256(path.read_bytes()).hexdigest()==info["sha256"], name)
        with zipfile.ZipFile(path) as archive:
            archive.extractall(root/name)
    result = dict(controls=controls(root), registry=registry(root))
    for repo,n in (("dotslash",79),("hld",22)):
        result[repo] = downstream(root, repo, n)
        result[repo]['trace'] = trace(root,repo,n)
    return result


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        report = audit(Path(tmp))
    rendered = json.dumps(report,indent=2,sort_keys=True)+"\n"
    if sys.argv[1:] == ["--write"]:
        (DATA/"results.json").write_text(rendered)
    else:
        require(json.loads(rendered)==json.loads((DATA/"results.json").read_text()),"drift")
    print(rendered)
