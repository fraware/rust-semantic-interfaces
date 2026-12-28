"""Measure warm Cargo behavior for the controlled production change."""
from pathlib import Path
import json
import tempfile
from history import OUT, call, checkout
from paths import digest, probe


def run(root):
    call(root,"compiler","rustc","-vV")
    call(root,"cargo","cargo","-V")
    src = root/"source"
    src.mkdir()
    data = checkout(src)["after"]["scale.rs"].encode()
    old = b"Some(npc_scale(npc.race, npc.sex_index, npc.npc_height))\n    } else {\n        None"
    if data.count(old) != 1:
        raise ValueError("fixture drift")
    changed = data.replace(old, old[:-4]+b"Some(2.0)")
    marked, info = probe(data,changed)
    work = root/"baseline"
    work.mkdir()
    (work/"Cargo.toml").write_text('[package]\nname="sample"\nversion="0.1.0"\nedition="2024"\n[lib]\npath="scale.rs"\n')
    results = {}
    for tag, source in [("old",data),("warm",data),("new",changed)]:
        if tag != "warm":
            (work/"scale.rs").write_bytes(source)
        raw = call(work,tag+"-cargo","cargo","test","--lib","--no-run","--offline",
                   "--message-format=json")
        artifacts = [obj for obj in map(json.loads,raw.splitlines())
                     if obj["reason"] == "compiler-artifact" and obj["executable"]]
        if len(artifacts) != 1:
            raise ValueError("unexpected build")
        item = artifacts[0]
        exe = Path(item["executable"])
        call(work,tag+"-native",str(exe),"--test-threads=1",required=False)
        results[tag] = dict(source=digest(source),fresh=item["fresh"],binary=digest(exe.read_bytes()))
    (OUT/"facts.json").write_text(json.dumps(dict(probe=info,results=results),indent=2))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        run(Path(tmp))
