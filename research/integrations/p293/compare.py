"""Matched input-policy comparison. All arms use the same Rust oracle and binary."""
import json
from pathlib import Path
import re
import sys
import tempfile
import time

from bind import discover
from constraints import generate
from derive import digest
from domains import emit_structured
from generate import functions
from refine import helpers
from runner import OUT, Trial
from symbolic import recover

HERE = Path(__file__).resolve().parent
ARMS = ("original", "uniform", "guided", "native")


def replacement(arm, policy):
    def make(name, index, ty):
        if index == 0:
            if not re.fullmatch(r"\[u8;\s*N\]", ty):
                raise ValueError("unexpected comparator array")
            if arm == "native":
                return ("native_bytes::<N>(p29_seed, "+str(policy=="decimal").lower()+
                        ", "+str(policy=="chord").lower()+")")
            return "::core::array::from_fn(|i| p29_pick(p29_seed, 1, i, 256) as u8)"
        if index != 1 or ty != "usize":
            raise ValueError("unexpected comparator scalar")
        if arm == "native":
            return "1 + usize::from(p29_seed) % N" if policy == "chord" else "usize::from(p29_seed) % (N+1)"
        return "p29_pick(p29_seed, 2, 0, N+1)"
    return make


def build(raw, name, arm, policy, key):
    before = time.monotonic()
    evidence = []
    if policy == "helper":
        raw, evidence = recover(raw, name)
        if not evidence:
            raise ValueError("missing helper")
    node, = functions(raw)[name]
    local = helpers(node)
    if arm == "original":
        meta, test = emit_structured(raw, name)
    else:
        external = None if arm == "guided" else replacement(arm, policy)
        meta, test = generate(raw, name, external)
    test = test.replace("mod p28_auto {", "mod "+key+" {", 1)
    if local:
        test = test.replace("    fn run", "\n".join(local.values())+"\n    fn run", 1)
    baseline = digest(test.encode())
    if arm == "native":
        test = test.replace("    fn run", (HERE/"native.rs").read_text()+"\n    fn run", 1)
    if policy == "helper":
        var = evidence[0]["binding"]
        marker = "p28_hits[0]+=1;"
        test = test.replace(marker, 'println!("P293 arm {} {}", p29_seed, '+var+'.is_some()); '+marker, 1)
    for i in range(len(meta["assertions"])):
        mark = f"p28_hits[{i}]+=1;"
        if test.count(mark) != 1:
            raise ValueError("unrecognized assertion instrumentation")
        test = test.replace(mark, f'if p28_hits[{i}] == 0 {{ println!("P293 first {i} {{}}", p29_seed); }} '+mark)
    meta.update(key=key, sha256=digest(test.encode()), uninstrumented=baseline,
                recovered=evidence, seconds=time.monotonic()-before)
    return meta, test


def run(trial, policies):
    t = time.monotonic()
    inventory = list(discover(trial.base, fallback=emit_structured))
    (OUT/"inventory.json").write_text(json.dumps([e for e,_ in inventory],indent=2))
    report = {"discovery_seconds": time.monotonic()-t, "probes": {}}
    hosts, packages = {}, set()
    for name,policy in policies.items():
        entry, = [e for e,_ in inventory if e.get("harness") == name]
        raw = (trial.base/entry["source"]).read_bytes()
        host = trial.base/entry["host"]
        packages.add(entry["package"])
        arms = ("guided",) if policy == "helper" else ARMS
        for arm in arms:
            key = entry.get("key","p293_"+digest(name.encode())[:16])
            if arm != "original":
                key += "_"+arm
            meta, program = build(raw, name, arm, policy, key)
            if arm == "original" and meta["uninstrumented"] != entry["program"]:
                raise ValueError("baseline changed")
            if len(meta["assertions"]) != len(entry["sites"]):
                raise ValueError("site drift")
            report["probes"][key] = dict(name=name, arm=arm, meta=meta)
            (OUT/(key+".rs")).write_text(program)
            hosts.setdefault(host,[]).append(program)
    (OUT/"plan.json").write_text(json.dumps(report,indent=2))
    package, = packages
    originals = {p:p.read_bytes() for p in hosts}
    try:
        for host,tests in hosts.items():
            host.write_bytes(originals[host]+"".join(tests).encode())
        log = trial.call("compile","cargo","test","--locked","--lib","-p",package,
                         "--no-run","--message-format=json",timeout=600)
        if trial.events[-1]["rc"]:
            for line in log.splitlines():
                msg = json.loads(line).get("message",{})
                if msg.get("level") == "error":
                    print(msg.get("rendered","")[:600])
            raise ValueError("could not compile shared test binary")
        exe, = [v["executable"] for v in map(json.loads, log.splitlines())
                if v.get("executable") and v.get("profile",{}).get("test")]
        keys = list(report["probes"])
        for order, schedule in enumerate((keys,keys[::-1])):
            for key in schedule:
                out = trial.call(f"run{order}-{key}",exe,key+"::p28_challenge","--nocapture",timeout=15)
                print(key, [line for line in out.splitlines() if line.startswith("P28 ")])
                if trial.events[-1]["rc"] or "test result: ok. 1 passed; 0 failed;" not in out:
                    raise ValueError("trial failed")
    finally:
        for path,raw in originals.items():
            path.write_bytes(raw)
    trial.call("clean","git","diff","--binary","--",check=True)
    if (OUT/"prepared.out").read_bytes() != (OUT/"clean.out").read_bytes():
        raise ValueError("working tree drift")


if __name__ == "__main__":
    project = sys.argv[1]
    case = json.loads((HERE.parent/"p29/development.json").read_text())[project]
    policies = json.loads((HERE/"targets.json").read_text())[project]
    with tempfile.TemporaryDirectory() as tmp:
        trial = Trial(Path(tmp), case["repo"], case["commit"], single=True)
        trial.call("prepared","git","diff","--binary","--",check=True)
        run(trial, policies)
