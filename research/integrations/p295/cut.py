"""Post-freeze optimization trial. One call on either harness for this source."""
import json
from pathlib import Path
import tempfile
import time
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
    measurements = []
    for i in range(3):
        start = time.monotonic()
        marked, info = probe(before,after,first_call=True)
        info["seconds"] = time.monotonic()-start
        if not info["cut"]:
            raise ValueError("missing cut")
        measurements.append(info)
        for tag,harness in [("whole",FULL),("other",OTHER)][::(-1)**i]:
            execute(root,tag+str(i),marked,harness,120)
    (OUT/"facts.json").write_text(json.dumps(measurements,indent=2))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        main(Path(tmp))
