"""Compare exact archived E7a per-root visits; do not infer causal identity from totals."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PINS = {
    "native": (16725544439, "892daa3c7665563791f204a129c23dcc030fa3d6f48bb65f54683319361c73b3"),
    "december": (16726756915, "daae35505a6bd440efba12691863beba4fff319a913f9adaa8cb4cbb8e479f11"),
}
FIELDS = ("visits", "empty", "operands", "demanded", "max_list", "intrinsic", "trivial", "early")


def read(pin):
    aid, expected = PINS[pin]
    p = ROOT / "evidence" / "archives" / f"github-actions-artifact-{aid}.zip"
    assert hashlib.sha256(p.read_bytes()).hexdigest() == expected
    roots = {}
    with zipfile.ZipFile(p) as z:
        assert z.testzip() is None
        for crate in ("arrayvec", "smallvec", "num_traits"):
            names = [n for n in z.namelist() if n == crate + ".tsv" or n.endswith("/" + crate + ".tsv")]
            assert len(names) == 1
            pending = []
            compared = {}
            for line in z.read(names[0]).decode().splitlines():
                row = line.split("\t")
                if row[0] == "EXCLUSION":
                    assert len(row) == 3
                    pending.append((row[1], int(row[2])))
                elif row[0] == "PROFILE":
                    assert len(row) == 11
                    key = (crate, row[1])
                    assert key not in roots
                    vals = dict(zip(FIELDS, map(int, row[3:]), strict=True))
                    assert len(pending) == vals["intrinsic"] + vals["trivial"]
                    roots[key] = {"decision": row[2], **vals, "excluded": pending}
                    pending = []
                elif row[0] == "COMPARE":
                    assert len(row) == 4 and row[1] not in compared
                    compared[row[1]] = row[2:]
            assert not pending
            assert set(compared) == {key[1] for key in roots if key[0] == crate}
            assert all(compared[k[1]] == [v["decision"], v["decision"]]
                       for k, v in roots.items() if k[0] == crate)
    assert len(roots) == 499
    return roots


def main():
    a, b = read("native"), read("december")
    common = sorted(a.keys() & b.keys())
    rows = []
    for key in common:
        x, y = a[key], b[key]
        delta = {k: x[k] - y[k] for k in FIELDS}
        rows.append({"crate": key[0], "root": key[1], "native": x, "december": y,
                     "delta": delta,
                     "decisions_equal": x["decision"] == y["decision"],
                     "visit_residual": delta["visits"] - delta["intrinsic"],
                     "empty_residual": delta["empty"] - delta["intrinsic"]})
    totals = {pin: {k: sum(v[k] for v in roots.values()) for k in FIELDS if k != "max_list"}
              for pin, roots in (("native", a), ("december", b))}
    report = {
        "scope": "archived per-root aggregates, not complete visit trace or causal intervention",
        "totals": totals, "common_roots": len(common),
        "native_only": sorted(a.keys() - b.keys()), "december_only": sorted(b.keys() - a.keys()),
        "roots_with_visit_change": sum(r["delta"]["visits"] != 0 for r in rows),
        "roots_with_intrinsic_change": sum(r["delta"]["intrinsic"] != 0 for r in rows),
        "roots_with_unexplained_visit_residual": sum(r["visit_residual"] != 0 for r in rows),
        "roots_with_unexplained_empty_residual": sum(r["empty_residual"] != 0 for r in rows),
        "roots_with_decision_change": sum(not r["decisions_equal"] for r in rows),
        "roots_with_operand_change": sum(r["delta"]["operands"] != 0 for r in rows),
        "native_exclusion_names": dict(Counter(n for v in a.values() for n, _ in v["excluded"])),
        "december_exclusion_names": dict(Counter(n for v in b.values() for n, _ in v["excluded"])),
        "all_native_excluded_empty": all(n == 0 for v in a.values() for _, n in v["excluded"]),
        "all_rows": rows,
    }
    out = ROOT / "evidence-evolution"
    out.mkdir(exist_ok=True)
    (out / "worklist-reconciliation.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k: v for k, v in report.items() if k != "all_rows"}, indent=2))


if __name__ == "__main__":
    main()
