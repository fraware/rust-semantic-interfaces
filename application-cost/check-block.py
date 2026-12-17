"""Fail closed on semantic or timing mismatches in a matched fixture block."""
import json
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "stock-control"))
from check import ARMS, expected_tables, observe, require


def read_time(path, exit_code):
    fields = path.read_text().strip().splitlines()[-1].split("\t")
    require(len(fields) == 5, "invalid GNU time row: " + str(path))
    wall, user, system, rss = map(float, fields[:4])
    require(all(math.isfinite(x) and x >= 0 for x in (wall, user, system, rss))
            and wall > 0 and rss > 0 and int(fields[4]) == exit_code, "invalid metric or exit: " + str(path))
    return {"wall_s": wall, "cpu_s": user + system, "max_rss_kib": int(rss), "exit": exit_code}


def main(out):
    block, order, mode = (out / "design.txt").read_text().splitlines()
    require(mode == "fixture" and sorted(order.split()) == sorted(ARMS), "bad design")
    expected = expected_tables((out / "expected.txt").read_text())
    observed = {}
    timings = {}
    for arm in ARMS:
        timings[arm] = {"build": read_time(out / f"{arm}-build-time.tsv", 0)}
        for phase in ("cold", "warmup", "warm"):
            prefix = f"{arm}-{phase}"
            require((out / f"{prefix}-exit.txt").read_text().strip() == "1", prefix + ": unexpected exit")
            observed[prefix] = observe((out / f"{prefix}-verification.log").read_text(), expected)
            timings[arm][phase] = read_time(out / f"{prefix}-time.tsv", 1)
    first = next(iter(observed.values()))
    require(all(v == first for v in observed.values()), "different semantic outcomes")
    (out / "block.json").write_text(json.dumps({
        "block": int(block), "order": order.split(), "timings": timings,
        "verified_executions": len(observed), "observation": first,
    }, indent=2) + "\n")
    print("A4 matched block: nine semantic checks passed")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
