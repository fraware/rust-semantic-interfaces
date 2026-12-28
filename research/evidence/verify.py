"""Offline byte-integrity and explicit coverage audit of Git-backed artifacts."""
import hashlib
import json
from pathlib import Path
import sys
import zipfile

root = Path(__file__).resolve().parents[1]
inv_path = root / "docs/run-inventory.json"
manifest_path = root / "evidence/manifest.json"

def require(condition, message):
    if not condition:
        raise ValueError(message)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def main():
    inv = json.loads(inv_path.read_text())
    manifest = json.loads(manifest_path.read_text())
    require(manifest["inventory_sha256"] == sha(inv_path.read_bytes()), "inventory digest")
    expected = {r["id"]: r for r in inv["runs"]}
    runs = manifest["runs"]
    require(len(runs) == len(expected) and {r["id"] for r in runs} == set(expected), "run coverage")
    counts = {"runs": len(runs), "completed": 0, "pending": 0, "empty_runs": 0, "archived": 0, "expired_not_preserved": 0}
    paths, ids = set(), set()
    for r in runs:
        require(r["head_sha"] == expected[r["id"]]["head_sha"], "head mismatch")
        if r["state"] == "pending":
            require(r["status"] != "completed" and not r["artifacts"], "pending contradiction")
            counts["pending"] += 1
            continue
        require(r["status"] == "completed", "nonterminal listed run")
        counts["completed"] += 1
        if r["state"] == "no_artifacts":
            require(not r["artifacts"], "empty-run contradiction")
            counts["empty_runs"] += 1
        else:
            require(r["state"] == "listed" and bool(r["artifacts"]), "invalid run state")
        for a in r["artifacts"]:
            require(a["id"] not in ids, "duplicate artifact id")
            ids.add(a["id"])
            if a["state"] == "expired_not_preserved":
                require(a["expired"] is True, "non-expired omission")
                counts["expired_not_preserved"] += 1
                continue
            require(a["state"] == "archived", "unknown artifact state")
            rel = f"archives/github-actions-artifact-{a['id']}.zip"
            require(a["path"] == rel and rel not in paths, "path mismatch")
            paths.add(rel)
            p = root / "evidence" / rel
            data = p.read_bytes()
            require(len(data) == a["size"] and sha(data) == a["sha256"], f"archive digest/size: {p.name}")
            require(a["advertised_digest"] == "sha256:" + a["sha256"], "API digest mismatch")
            with zipfile.ZipFile(p) as z:
                require(z.testzip() is None, f"CRC failure: {p.name}")
            counts["archived"] += 1
    actual = {f"archives/{p.name}" for p in (root/"evidence/archives").glob("*.zip")}
    require(actual == paths, "unlisted/missing ZIP")
    result = {"integrity": "passed", **counts, "scope": "archived bytes, not fresh experiments"}
    print(json.dumps(result, indent=2, sort_keys=True))

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Audit failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
