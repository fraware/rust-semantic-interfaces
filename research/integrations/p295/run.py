"""Shadow benchmark for a known, reviewed single-call Kani fixture."""
import json
import sys
import tempfile
import time
from pathlib import Path
from paths import probe, relational, digest
from history import OUT, FULL, OTHER, call, checkout


def execute(root, tag, data, harness, limit=420):
    path = root/tag
    path.mkdir()
    (path/"scale.rs").write_bytes(data)
    (OUT/(tag+".sha256")).write_text(digest(data))
    call(path, tag, "kani", "scale.rs", "--harness", harness, limit=limit, required=False)


def run(root, task):
    call(root,"verifier","kani","--version")
    before = checkout(root)["after"]["scale.rs"].encode()
    a = b"Some(npc_scale(npc.race, npc.sex_index, npc.npc_height))"
    b = a+b"\n    } else {\n        None"
    if before.count(b) != 1:
        raise ValueError("fixture drift")
    edits = {"else": before.replace(b,b[:-4]+b"Some(2.0)"),
             "then": before.replace(a,b"Some(2.0)"),
             "neutral": before.replace(b,b[:-4]+b"Option::None")}
    if task in ("old","new"):
        execute(root,task,before if task=="old" else edits["else"],FULL,900)
        return
    facts = {}
    for mode, after in edits.items():
        start = time.monotonic()
        marked, info = probe(before, after)
        paired = relational(before, after, "option_f32")
        info.update(seconds=time.monotonic()-start, paired=digest(paired))
        facts[mode] = info
        if mode == "else":
            execute(root,"whole-probe",marked,FULL)
            execute(root,"other-old",before,OTHER)
        execute(root,mode+"-probe",marked,OTHER)
        execute(root,mode+"-pair",paired,OTHER)
        execute(root,mode+"-shadow",after,OTHER)
    (OUT/"facts.json").write_text(json.dumps(facts,indent=2))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        run(Path(tmp),sys.argv[1])
