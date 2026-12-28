"""Two counterbalanced trials on one runner. Always run both full shadows."""
from pathlib import Path
import tempfile
import time
import json
from history import OUT, call, checkout, FULL, OTHER
from paths import probe
from run import execute


def main(root):
    call(root,"verifier","kani","--version")
    before = checkout(root)["after"]["scale.rs"].encode()
    old = b"Some(npc_scale(npc.race, npc.sex_index, npc.npc_height))\n    } else {\n        None"
    if before.count(old) != 1:
        raise ValueError("fixture drift")
    after = before.replace(old,old[:-4]+b"Some(2.0)")
    rows = []
    for i, order in enumerate([("full","screen"),("screen","full")]):
        row = {}
        for arm in order:
            start = time.monotonic()
            if arm == "full":
                execute(root,"full-whole"+str(i),after,FULL,600)
                execute(root,"full-other"+str(i),after,OTHER,60)
            else:
                marked, info = probe(before,after,first_call=True)
                if not info["cut"]:
                    raise ValueError("unsupported")
                row["info"] = info
                # Fixed schedule for comparison, not a live proof cache.
                execute(root,"probe-whole"+str(i),marked,FULL,60)
                execute(root,"probe-other"+str(i),marked,OTHER,60)
                execute(root,"screen-other"+str(i),after,OTHER,60)
            row[arm] = time.monotonic()-start
        rows.append(row)
        (OUT/"facts.json").write_text(json.dumps(rows,indent=2))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        main(Path(tmp))
