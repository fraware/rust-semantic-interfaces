"""Recheck fresh A4 Smallvec campaign evidence and report frozen matched statistics.

Read-only original-run API access. Preserve absent/failed blocks; never infer
an upgrade/measurement success from artifact presence alone.
"""
from collections import Counter
import hashlib
import itertools
import json
import math
from pathlib import Path
import random
import re
import statistics
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
CAMPAIGNS = {
    "primary": (50465403993, "b5e3f4ca473670f8eb1b20e10707eed3bd315b28"),
    "duplicate": (50465453642, "50d48eae66f4732d9ef15910494aecabf14d01b2"),
}
# The earliest launch is primary. Do not select or pool by observed results.
FROZEN_BLOBS = {
    "smallvec-cost/run.sh": "28d33fc606540463014679b2025a72363ee5cfed",
    "smallvec-cost/build.sh": "b03178aa104ea1835a0fea9b31b3750946df9a8e",
    "smallvec-cost/check-block.py": "482adb51d9e420fcb47d29548155e7771744d7ab",
    "external-smallvec/prepare.sh": "bb136345cce3d3ea30446a99c32d45982a07a691",
    "external-smallvec/check.py": "4177557e45f8d75b36a61fafe78f585e2de9c545",
    "integration/migrate.py": "a879bfb23d0e418c9df22dfdac690d1ef72b2617",
    "integration/rustc_wrapper.py": "137db2cdef94947854416c1484da64e3d6f9e4f2",
    "review/candidate.patch": "cf968ad01c8026eab4bdb6d8e7b82b251cb42f99",
}
REPO = "fraware/rust-semantic-interfaces"
A, B, C = ARMS = ("stock", "patched-original", "patched-migrated")
ORDERS = {1: [B, A, C], 2: [A, C, B], 3: [C, B, A],
          4: [A, B, C], 5: [B, C, A], 6: [C, A, B]}
METRICS = ("wall_s", "cpu_s", "max_rss_kib")
PHASES = ("build", "cold", "warm")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def api(path):
    return subprocess.check_output(["gh", "api", "--method", "GET", path])


def get_json(path):
    return json.loads(api(path))


def fetch_zip(meta):
    data = api(f"repos/{REPO}/actions/artifacts/{meta['id']}/zip")
    require(meta.get("digest") == "sha256:" + hashlib.sha256(data).hexdigest(),
            f"artifact digest mismatch: {meta['id']}")
    return data


def load_block(data, block, revision):
    with tempfile.TemporaryDirectory() as td:
        path = Path(td)
        archive = path / "original.zip"
        archive.write_bytes(data)
        with zipfile.ZipFile(archive) as z:
            require(z.testzip() is None, "corrupt ZIP")
            seen = set()
            for item in z.infolist():
                if item.is_dir():
                    continue
                name = Path(item.filename).name
                require(name not in seen and re.fullmatch(r"[a-zA-Z0-9_.-]+", name)
                        and name not in ("original.zip", ".", ".."), "invalid/duplicate member")
                seen.add(name)
                require(item.file_size <= 30_000_000, "oversize member")
                (path / name).write_bytes(z.read(item))
        def read(name):
            return (path / name).read_bytes()
        def equal(left, right):
            require(read(left) == read(right), f"block {block}: {left} != {right}")
        require(read("revision.txt").decode().strip() == revision, "wrong revision")
        require(read("campaign.txt").decode().splitlines() == [
            "protocol_base=08a977a05416cab430ca22384edd3d583bb012a6",
            f"campaign_revision={revision}",
            "job_timeout_minutes=90",
            "experiment_step_timeout_minutes=82",
            "application_timeout_seconds=180",
            "old_and_new_blocks_must_not_be_pooled=true",
        ], "wrong frozen campaign manifest")
        require(b"commit-hash: 137d1d49458b73b7b85d2c1599d8730886d65e47" in read("compiler.txt"), "wrong Rust")
        require(read("kani-revision.txt").decode().strip() == "5cc279ed661517b473331148347c7c8c72523c9e", "wrong Kani")
        require(read("charon.txt").decode().strip().startswith("01d8875fd599a2a38f56fb96fed6880b8492fb09 "), "wrong Charon")
        require(read("cbmc-version.txt").decode().startswith("6.11.0"), "wrong CBMC")
        require(not read("stock-wrapper.tsv") and not read("stock-source.patch")
                and not read("patched-original-source.patch") and bool(read("patched-migrated-source.patch")), "wrong treatment")
        for arm in ARMS:
            equal("stock-before.txt", arm + "-stock-after.txt")
            equal("stock-Cargo.lock", arm + "-Cargo.lock")
            equal("stock-fixture.txt", arm + "-fixture.txt")
            require(bool(read(arm + "-sysroot.txt")), "missing build hashes")
            if arm != A:
                require(b"kani_compiler\t" in read(arm + "-wrapper.tsv"), "missing wrapper evidence")
        require(bool(read("std-lock-before.txt")) and bool(read("environment.txt")), "missing environment")
        require(hashlib.sha256(read("smallvec-Cargo.lock")).hexdigest()=="b3af81f1dfb000775e771550e8a0b7b14c3e7bd3e621ad819ef0c7cec0606192","wrong frozen lock")
        equal("smallvec-source-hashes.txt","stock-fixture.txt")
        equal("smallvec-Cargo.lock","stock-Cargo.lock")
        original = json.loads(read("block.json"))
        # Replay the original frozen acceptance checker from raw logs and GNU time rows.
        subprocess.run([sys.executable, str(ROOT / "smallvec-cost/check-block.py"), str(path)], check=True)
        replayed = json.loads(read("block.json"))
        require(original == replayed, "summary does not reproduce from raw files")
        require(replayed["block"] == block and replayed["order"] == ORDERS[block], "wrong order")
        require(replayed["verified_executions"] == 9, "missing semantic checks")
        replayed["provenance"] = {
            k: hashlib.sha256(read(k)).hexdigest() for k in (
                "smallvec-feasibility.log", "smallvec-source-hashes.txt", "smallvec-Cargo.lock", "workspace-Cargo.lock", "stock-Cargo.lock",
                "stock-fixture.txt", "candidate.patch", "patched-migrated-source.patch")
        }
        replayed["environment"] = read("environment.txt").decode()
        return replayed


def estimates(blocks):
    require(set(blocks) == set(ORDERS), "all six blocks required for estimates")
    require({tuple(b["order"]) for b in blocks.values()} == set(itertools.permutations(ARMS)), "not counterbalanced")
    report = {}
    for phase in PHASES:
        report[phase] = {}
        for metric in METRICS:
            report[phase][metric] = {}
            for name, numerator, denominator in (("B/A", B, A), ("C/B", C, B), ("C/A", C, A)):
                pairs = [(blocks[i]["timings"][numerator][phase][metric],
                          blocks[i]["timings"][denominator][phase][metric]) for i in sorted(blocks)]
                require(all(math.isfinite(x) and math.isfinite(y) and min(x,y)>0 for x,y in pairs), "nonpositive metric")
                logs = [math.log(x/y) for x,y in pairs]
                rng = random.Random(20261217)
                boot = sorted(math.exp(statistics.median(rng.choices(logs, k=len(logs)))) for _ in range(10000))
                report[phase][metric][name] = {
                    "pairs_numerator_denominator": pairs,
                    "median_paired_ratio": math.exp(statistics.median(logs)),
                    "median_paired_difference": statistics.median(x-y for x,y in pairs),
                    "descriptive_bootstrap_percentile_95": [boot[249], boot[9749]],
                    "min_max_pair_ratio": [min(x/y for x,y in pairs), max(x/y for x,y in pairs)]
                }
    return report


def main(campaign):
    run_id, revision = CAMPAIGNS[campaign]
    out = ROOT / "evidence-smallvec-analysis" / campaign
    out.mkdir(parents=True, exist_ok=True)
    run = get_json(f"repos/{REPO}/actions/runs/{run_id}")
    require(run["head_sha"] == revision and run["id"] == run_id, "wrong run")
    require(run["head_branch"] == "review/a4-smallvec-cost-complete" and
            run["event"] == "push" and run["path"] == ".github/workflows/smallvec-cost.yml",
            "wrong workflow provenance")
    tree = get_json(f"repos/{REPO}/git/trees/{revision}?recursive=1")
    require(tree.get("truncated") is False, "truncated source tree")
    entries = {entry["path"]: entry for entry in tree["tree"]}
    require(all(entries.get(path, {}).get("type") == "blob" and
                entries[path]["sha"] == digest for path, digest in FROZEN_BLOBS.items()),
            "experimental source blob mismatch")
    (out / "frozen-source.json").write_text(json.dumps({
        path: entries[path]["sha"] for path in FROZEN_BLOBS
    }, indent=2) + "\n")
    require(run["status"]=="completed" and run["run_attempt"]==1,"require original terminal first attempt")
    jobs = get_json(f"repos/{REPO}/actions/runs/{run_id}/jobs?per_page=100")
    require(jobs["total_count"] == len(jobs["jobs"]) == 6, "unexpected job inventory")
    metadata = get_json(f"repos/{REPO}/actions/runs/{run_id}/artifacts?per_page=100")
    require(metadata["total_count"] == len(metadata["artifacts"]), "incomplete artifact list")
    (out / "run.json").write_text(json.dumps(run, indent=2)+"\n")
    (out / "jobs.json").write_text(json.dumps(jobs, indent=2)+"\n")
    (out / "artifacts.json").write_text(json.dumps(metadata, indent=2)+"\n")
    blocks, pending, failures, sources = {}, [], [], {}
    for block in ORDERS:
        selected = [j for j in jobs["jobs"] if j["name"].startswith(f"control ({block},")]
        require(len(selected)==1, "wrong job identity")
        j = selected[0]
        if j["status"] != "completed":
            pending.append(block)
            continue
        if j["conclusion"] != "success":
            failures.append({"block": block, "conclusion": j["conclusion"], "job": j["id"], "artifacts": [a["id"] for a in metadata["artifacts"] if a["name"]==f"smallvec-cost-complete-block-{block}"]})
            continue
        steps = j.get("steps", [])
        require(sum(s["name"] == "Verify frozen experimental source" and
                    s["status"] == "completed" and s["conclusion"] == "success"
                    for s in steps) == 1, "missing successful source preflight")
        found = [a for a in metadata["artifacts"] if a["name"]==f"smallvec-cost-complete-block-{block}"]
        require(len(found)==1 and not found[0]["expired"], "successful block missing unique artifact")
        sources[block] = {"id": found[0]["id"], "digest": found[0]["digest"], "job": j["id"]}
        blocks[block] = load_block(fetch_zip(found[0]), block, revision)
    if blocks:
        first = next(iter(blocks.values()))
        require(all(b["observation"]==first["observation"] and b["provenance"]==first["provenance"] for b in blocks.values()),
                "cross-block observation or provenance mismatch")
    complete = len(blocks) == 6 and not pending and not failures
    require(not complete or run["conclusion"] == "success", "six successful jobs but campaign did not succeed")
    report = {"campaign_role": campaign, "original_run": run_id, "original_revision": revision, "run_status": run["status"],
              "run_conclusion": run["conclusion"], "complete_blocks": sorted(blocks),
              "pending_blocks": pending, "failed_blocks": failures, "sources": sources,
              "blocks": blocks, "estimates": estimates(blocks) if complete else None,
              "scope": "matched selected external Smallvec pilot; no independent human reproduction or accepted overhead budget"}
    (out / "analysis.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k not in ("blocks", "estimates")},indent=2))
    if report["estimates"]:
        for phase in PHASES:
            for metric in METRICS:
                for contrast,v in report["estimates"][phase][metric].items():
                    print(f"ESTIMATE\t{phase}\t{metric}\t{contrast}\t{v['median_paired_ratio']:.6f}\t"
                          f"{v['median_paired_difference']:.6f}\t{v['descriptive_bootstrap_percentile_95'][0]:.6f}\t"
                          f"{v['descriptive_bootstrap_percentile_95'][1]:.6f}")
    else:
        for i,b in blocks.items():
            for arm in ARMS:
                for phase in PHASES:
                    m=b["timings"][arm][phase]
                    print(f"RAW\t{i}\t{arm}\t{phase}\t{m['wall_s']}\t{m['cpu_s']}\t{m['max_rss_kib']}")


if __name__ == "__main__":
    require(len(sys.argv) == 2 and sys.argv[1] in CAMPAIGNS, "select primary or duplicate")
    main(sys.argv[1])
