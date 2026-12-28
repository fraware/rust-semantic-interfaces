"""Fail closed on semantic or timing mismatches in a matched fixture block."""
import json
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "external-smallvec"))
from check import ARMS, observe, require


def read_time(path, exit_code):
    fields = path.read_text().strip().splitlines()[-1].split("\t")
    require(len(fields) == 5, "invalid GNU time row: " + str(path))
    wall, user, system, rss = map(float, fields[:4])
    require(all(math.isfinite(x) and x >= 0 for x in (wall, user, system, rss))
            and wall > 0 and rss > 0 and int(fields[4]) == exit_code, "invalid metric or exit: " + str(path))
    return {"wall_s": wall, "cpu_s": user + system, "max_rss_kib": int(rss), "exit": exit_code}


def main(out):
    block, order, mode = (out / "design.txt").read_text().splitlines()
    require(mode == "external-cost" and sorted(order.split()) == sorted(ARMS), "bad design")
    expected = observe((out / "smallvec-feasibility.log").read_text())
    require(len(expected["tables"]["skipped"]) == 108, "wrong frozen coverage")
    observed = {}
    timings = {}
    for arm in ARMS:
        timings[arm] = {"build": read_time(out / f"{arm}-build-time.tsv", 0)}
        for phase in ("cold", "warmup", "warm"):
            prefix = f"{arm}-{phase}"
            require((out / f"{prefix}-exit.txt").read_text().strip() == "1", prefix + ": unexpected exit")
            observed[prefix] = observe((out / f"{prefix}-verification.log").read_text())
            timings[arm][phase] = read_time(out / f"{prefix}-time.tsv", 1)
    first = next(iter(observed.values()))
    require(all(v == first == expected for v in observed.values()), "different semantic outcomes")
    (out / "block.json").write_text(json.dumps({
        "block": int(block), "order": order.split(), "timings": timings,
        "verified_executions": len(observed), "observation": first,
    }, indent=2) + "\n")
    print("Smallvec matched block: nine exact stock outcome checks passed")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
