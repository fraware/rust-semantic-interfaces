"""Isolated native probes on disposable Linux runners. No edits to tracked originals survive."""
import gzip
import json
from pathlib import Path
import re
import subprocess
import tempfile

from derive import digest
from generate import PARSER, walk
from runner import OUT
from refine import guided


def classify(out, rc, key, size):
    """Only a unique named test with a well-formed record can contribute hits."""
    if rc in (124, 137, -9):
        return {"status": "timeout"}
    records = [line for line in out.splitlines() if line.startswith("P28 ")]
    if not records and rc:
        return {"status": "command failure"}
    if len(records) != 1 or out.splitlines().count("running 1 test") != 1:
        return {"status": "unresolved"}
    if rc:
        return {"status": "panic candidate" if records[0].startswith("P28 witness ")
                else "command failure"}
    if not re.search(r"^test (?:\S+::)?"+re.escape(key)+r"::p28_challenge \.\.\. ok$", out, re.M):
        return {"status": "wrong test"}
    match = re.fullmatch(r"P28 completed ([1-9]\d*) hits (\[[0-9, ]+\])", records[0])
    if not match or "test result: ok. 1 passed; 0 failed;" not in out:
        return {"status": "unresolved"}
    try:
        hits = json.loads(match[2])
    except ValueError:
        return {"status": "unresolved"}
    if len(hits) != size or not size:
        return {"status": "site mismatch"}
    return dict(status="sampled" if all(hits) else "missing coverage",
                trials=int(match[1]), hits=hits)


def locations(root, data, host, limit):
    """Keep positive function-entry regions in original workspace sources only."""
    found = {}
    trees = {}
    for unit in data["data"]:
        for fn in unit["functions"]:
            if fn["count"] < 1 or not fn["regions"]:
                continue
            row, col, _, _, count, file_id, *_ = fn["regions"][0]
            path = (root/fn["filenames"][file_id]).resolve()
            if count < 1 or not path.is_relative_to(root) or not path.is_file():
                continue
            rel = str(path.relative_to(root))
            if "target" in path.relative_to(root).parts or (rel == host and row > limit):
                continue
            if rel not in trees:
                raw = path.read_bytes()
                tree = PARSER.parse(raw)
                trees[rel] = [n for n in walk(tree.root_node) if n.type == "function_item"]
            candidates = [n for n in trees[rel] if n.start_point.row+1 <= row <= n.end_point.row+1]
            if len(candidates) != 1:
                continue
            node = candidates[0]
            name = node.child_by_field_name("name").text.decode()
            item = (rel, node.start_point.row+1, name, digest(node.text))
            found[item] = found.get(item, 0) + fn["count"]
    return [dict(path=p, line=l, function=n, sha256=s, entries=c)
            for (p,l,n,s),c in sorted(found.items())]


def observe(trial, entry, program, tools, wrapper, work):
    key = entry["key"]
    host = trial.base/entry["host"]
    before = host.read_bytes()
    (OUT/(key+".rs")).write_text(program)
    cmd = ["cargo", "test", "--locked", "--lib", "-p", entry["package"],
           key+"::p28_challenge", "--", "--nocapture"]
    result = {}
    try:
        host.write_bytes(before+program.encode())
        profile = work/(key+".profraw")
        for mode, env in [("plain", []), ("traced", ["RUSTC_WORKSPACE_WRAPPER="+str(wrapper),
                                                     "LLVM_PROFILE_FILE="+str(profile)])]:
            output = trial.call(key+"-"+mode, "env", *env, *cmd, timeout=240)
            result[mode] = classify(output, trial.events[-1]["rc"], key, len(entry["sites"]))
        if result["plain"] != result["traced"] or "hits" not in result["plain"]:
            result["trace"] = "no matching observation"
            return result
        if not profile.is_file():
            result["trace"] = "profile unavailable"
            return result
        executable, = re.findall(r"Running unittests .+ \((.+)\)\s*$",
                                  (OUT/(key+"-traced.err")).read_text(), re.M)
        merged = work/(key+".profdata")
        trial.call(key+"-merge", tools/"llvm-profdata", "merge", "-sparse", profile,
                   "-o", merged, check=True)
        log = trial.call(key+"-export", tools/"llvm-cov", "export", executable,
                         "-instr-profile="+str(merged), check=True)
        path = OUT/(key+"-export.out")
        path.with_suffix(".json.gz").write_bytes(gzip.compress(path.read_bytes(), mtime=0))
        path.unlink()
        result["functions"] = locations(trial.base, json.loads(log), entry["host"],
                                        len(before.splitlines()))
        result["trace"] = "observed" if result["functions"] else "no mapped function"
        return result
    except (subprocess.CalledProcessError, ValueError, OSError) as exc:
        result["trace"] = "unresolved: "+str(exc)
        return result
    finally:
        host.write_bytes(before)


def execute(trial, inventory, *, retry=True):
    sysroot = Path(trial.call("sysroot", "rustc", "--print", "sysroot", check=True).strip())
    target = re.search(r"^host: (\S+)", (OUT/"compiler.txt").read_text(), re.M)[1]
    tools = sysroot/"lib/rustlib"/target/"bin"
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        wrapper = work/"instrument"
        wrapper.write_text('#!/bin/sh\nfor arg in "$@"; do\n'
                           '  if [ "$arg" = --test ]; then exec "$@" -Cinstrument-coverage; fi\n'
                           'done\nexec "$@"\n')
        wrapper.chmod(0o700)
        for entry, program in inventory:
            if not program:
                continue
            key = entry["key"]
            if key in results or digest(program.encode()) != entry["program"]:
                raise ValueError("ambiguous probe identity")
            r = observe(trial, entry, program, tools, wrapper, work)
            if (retry and r.get("plain") == r.get("traced") and
                    r.get("plain", {}).get("status") == "missing coverage"):
                alternate = guided((trial.base/entry["source"]).read_bytes(), entry["inputs"],
                                   program, r["plain"]["trials"])
                if alternate:
                    # Use separate log names while isolating the guided test module.
                    alt_key = key+"_guided"
                    alternate = alternate.replace("mod "+key+" {", "mod "+alt_key+" {", 1)
                    r["guided"] = observe(trial, dict(entry, key=alt_key), alternate, tools, wrapper, work)
                    print("GUIDED", entry["harness"], r["guided"].get("plain"), flush=True)
            results[key] = r
            print("OBS", entry["harness"], r.get("plain"), r["trace"],
                  [x["function"] for x in r.get("functions", [])][:10], flush=True)
            (OUT/"observations.json").write_text(json.dumps(results, indent=2))
    trial.call("clean", "git", "diff", "--binary", "--", check=True)
    if (OUT/"clean.out").read_bytes() != (OUT/"prepared.out").read_bytes():
        raise ValueError("source drift after preparation")
    if (trial.base/"Cargo.lock").read_bytes() != trial.lock:
        raise ValueError("dependency drift")
