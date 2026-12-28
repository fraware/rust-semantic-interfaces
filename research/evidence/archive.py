"""Archive historical Actions artifacts into the private reference branch.
Read explicit run inventory, never execute archive contents. Fail closed on
download/integrity errors or obvious credential material. No external storage.
"""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
REPO = "fraware/rust-semantic-interfaces"
BRANCH = "refs/heads/review/project-reference"
OUT = ROOT / "evidence"
LIMIT = 64 * 1024 * 1024
UNPACKED_LIMIT = 256 * 1024 * 1024
PATTERNS = [
    rb"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----",
    rb"\bgh[pousr]_[A-Za-z0-9]{30,}\b",
    rb"\bgithub_pat_[A-Za-z0-9_]{35,}\b",
    rb"\bAKIA[0-9A-Z]{16}\b",
]

def api(path):
    return json.loads(subprocess.check_output(["gh", "api", path], timeout=120))

def digest(data):
    return hashlib.sha256(data).hexdigest()

def validate_zip(data):
    if len(data) > LIMIT:
        raise ValueError("archive exceeds size limit")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if sum(i.file_size for i in z.infolist()) > UNPACKED_LIMIT:
            raise ValueError("uncompressed archive exceeds size limit")
        if z.testzip() is not None:
            raise ValueError("ZIP CRC check failed")
        for i in z.infolist():
            if i.is_dir():
                continue
            content = z.read(i)
            if any(re.search(p, content) for p in PATTERNS):
                raise ValueError("possible credential material; manual review required")

def all_artifacts(run_id):
    page = 1
    items = []
    while True:
        response = api(f"repos/{REPO}/actions/runs/{run_id}/artifacts?per_page=100&page={page}")
        batch = response["artifacts"]
        items.extend(batch)
        if len(items) >= response["total_count"]:
            if len(items) != response["total_count"] or len({a["id"] for a in items}) != len(items):
                raise ValueError("artifact listing changed or duplicate IDs")
            return items
        if not batch:
            raise ValueError("incomplete artifact pagination")
        page += 1

def main():
    if os.environ.get("GITHUB_REPOSITORY") != REPO or os.environ.get("GITHUB_REF") != BRANCH:
        raise SystemExit("refusing archive outside private reference branch")
    inventory = json.loads((ROOT / "docs/run-inventory.json").read_text())
    previous = {}
    manifest_path = OUT / "manifest.json"
    if manifest_path.exists():
        previous = {a["id"]: a for r in json.loads(manifest_path.read_text())["runs"] for a in r["artifacts"] if a["state"] == "archived"}
    (OUT / "archives").mkdir(parents=True, exist_ok=True)
    records = []
    for expected in inventory["runs"]:
        run = api(f"repos/{REPO}/actions/runs/{expected['id']}")
        if run["head_sha"] != expected["head_sha"]:
            raise ValueError("run revision mismatch")
        rec = {"id": run["id"], "name": run["name"], "head_sha": run["head_sha"],
               "status": run["status"], "conclusion": run["conclusion"], "artifacts": []}
        if run["status"] != "completed":
            rec["state"] = "pending"
            records.append(rec)
            continue
        artifacts = all_artifacts(run["id"])
        for a in sorted(artifacts, key=lambda a: a["id"]):
            aid = a["id"]
            rel = f"archives/github-actions-artifact-{aid}.zip"
            target = OUT / rel
            entry = {"id": aid, "name": a["name"], "size": a["size_in_bytes"],
                     "advertised_digest": a.get("digest"), "expired": a["expired"]}
            old = previous.get(aid)
            if target.is_file() and old:
                data = target.read_bytes()
                if digest(data) != old["sha256"]:
                    raise ValueError(f"prior archive integrity mismatch: {aid}")
            elif a["expired"]:
                entry["state"] = "expired_not_preserved"
                rec["artifacts"].append(entry)
                continue
            else:
                if a["size_in_bytes"] > LIMIT:
                    raise ValueError(f"artifact too large: {aid}")
                data = subprocess.check_output(["gh", "api", f"repos/{REPO}/actions/artifacts/{aid}/zip"], timeout=180)
            got = digest(data)
            if entry["advertised_digest"] != f"sha256:{got}" or len(data) != entry["size"]:
                raise ValueError(f"advertised digest or size mismatch: {aid}")
            validate_zip(data)
            target.write_bytes(data)
            entry.update(state="archived", path=rel, sha256=got)
            rec["artifacts"].append(entry)
        rec["state"] = "listed" if artifacts else "no_artifacts"
        records.append(rec)
        print(f"run {run['id']}: {rec['state']}; {len(rec['artifacts'])} artifacts", flush=True)
    # Keep archives for snapshot-listed artifacts only; never silently delete old bytes.
    listed = {a["id"] for r in records for a in r["artifacts"]}
    if not set(previous).issubset(listed):
        raise ValueError("previously archived artifact no longer listed; manual manifest reconciliation needed")
    manifest = {"schema": 1, "repository": REPO, "inventory_sha256": digest((ROOT/"docs/run-inventory.json").read_bytes()),
                "archive_workflow_run": os.environ["GITHUB_RUN_ID"], "runs": records}
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    print("Archive transfer complete; independent integrity verifier follows.", flush=True)

if __name__ == "__main__":
    main()
