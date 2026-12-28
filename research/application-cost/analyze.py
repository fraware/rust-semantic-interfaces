"""Recheck archived A4 fixture evidence and report pre-specified matched statistics.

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
OUT = ROOT / "evidence-a4-analysis"
RUN = 50062774771
# Terminal original run: require no pending job status.
REV = "2d442b591b8d7e928470da2f60707d9cf907e796"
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


def load_block(data, block):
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
        require(read("revision.txt").decode().strip() == REV, "wrong revision")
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
        original = json.loads(read("block.json"))
        # Replay the original frozen acceptance checker from raw logs and GNU time rows.
        subprocess.run([sys.executable, str(ROOT / "application-cost/check-block.py"), str(path)], check=True)
        replayed = json.loads(read("block.json"))
        require(original == replayed, "summary does not reproduce from raw files")
        require(replayed["block"] == block and replayed["order"] == ORDERS[block], "wrong order")
        require(replayed["verified_executions"] == 9, "missing semantic checks")
        replayed["provenance"] = {
            k: hashlib.sha256(read(k)).hexdigest() for k in (
                "expected.txt", "workspace-Cargo.lock", "stock-Cargo.lock",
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


def feasibility(jobs, metadata):
    job = [j for j in jobs["jobs"] if j["name"].startswith("integration (0,")]
    require(len(job)==1,"missing feasibility job")
    j=job[0]
    result={"job":j["id"],"status":j["status"],"conclusion":j["conclusion"]}
    if j["status"]!="completed":
        return result
    found=[a for a in metadata["artifacts"] if a["name"]=="a4-feasibility-block-0"]
    if not found:
        return {**result,"artifact_status":"missing"}
    require(len(found)==1 and not found[0]["expired"],"ambiguous feasibility evidence")
    result["artifact"]={"id":found[0]["id"],"digest":found[0]["digest"]}
    import io
    with zipfile.ZipFile(io.BytesIO(fetch_zip(found[0]))) as z:
        require(z.testzip() is None,"corrupt feasibility archive")
        members={}
        for i in z.infolist():
            if not i.is_dir():
                name=Path(i.filename).name
                require(name not in members,"duplicate member")
                members[name]=i
        def read(name):
            return z.read(members[name]).decode(errors="replace") if name in members else None
        result["recorded_revision"]=read("revision.txt")
        if result["recorded_revision"] is not None:
            require(result["recorded_revision"].strip()==REV,"wrong feasibility revision")
        result["libraries"]={}
        for name in ("arrayvec","smallvec","num-traits"):
            log=read(name+"-feasibility.log")
            lock=read(name+"-lock-exit.txt")
            exit_code=read(name+"-exit.txt")
            summary=re.findall(r"Complete - .*?successfully verified functions, .*?failures, .*?total\.",log or "")
            result["libraries"][name]={"lock_exit":int(lock) if lock is not None else None,
                "verification_exit":int(exit_code) if exit_code is not None else None,
                "lock_changed":name+"-lock-changed.txt" in members,
                "summary":summary,
                "panic_or_ice":bool(re.search(r"panicked at|internal compiler error|Kani unexpectedly panicked",log or "",re.I)),
                "diagnostic_lines":[line for line in (log or "").splitlines() if re.search(r"^error|^warning:.*(failed|unsupported)",line)][:20],
                "standalone_lock_sha256":hashlib.sha256(z.read(members[name+"-Cargo.lock"])).hexdigest() if name+"-Cargo.lock" in members else None,
                "log_available":log is not None}
    return result


def main():
    OUT.mkdir(exist_ok=True)
    run = get_json(f"repos/{REPO}/actions/runs/{RUN}")
    require(run["head_sha"] == REV and run["id"] == RUN, "wrong run")
    require(run["status"] == "completed", "original run not terminal")
    jobs = get_json(f"repos/{REPO}/actions/runs/{RUN}/jobs?per_page=100")
    require(jobs["total_count"] == len(jobs["jobs"]) == 7, "unexpected job inventory")
    metadata = get_json(f"repos/{REPO}/actions/runs/{RUN}/artifacts?per_page=100")
    require(metadata["total_count"] == len(metadata["artifacts"]), "incomplete artifact list")
    (OUT / "run.json").write_text(json.dumps(run, indent=2)+"\n")
    (OUT / "jobs.json").write_text(json.dumps(jobs, indent=2)+"\n")
    (OUT / "artifacts.json").write_text(json.dumps(metadata, indent=2)+"\n")
    blocks, pending, failures, sources = {}, [], [], {}
    for block in ORDERS:
        selected = [j for j in jobs["jobs"] if j["name"].startswith(f"integration ({block},")]
        require(len(selected)==1, "wrong job identity")
        j = selected[0]
        if j["status"] != "completed":
            pending.append(block)
            continue
        if j["conclusion"] != "success":
            failures.append({"block": block, "conclusion": j["conclusion"]})
            continue
        found = [a for a in metadata["artifacts"] if a["name"]==f"a4-fixture-block-{block}"]
        require(len(found)==1 and not found[0]["expired"], "successful block missing unique artifact")
        sources[block] = {"id": found[0]["id"], "digest": found[0]["digest"], "job": j["id"]}
        blocks[block] = load_block(fetch_zip(found[0]), block)
    if blocks:
        first = next(iter(blocks.values()))
        require(all(b["observation"]==first["observation"] and b["provenance"]==first["provenance"] for b in blocks.values()),
                "cross-block observation or provenance mismatch")
    report = {"original_run": RUN, "original_revision": REV, "run_status": run["status"],
              "run_conclusion": run["conclusion"], "complete_blocks": sorted(blocks),
              "pending_blocks": pending, "failed_blocks": failures, "sources": sources,
              "blocks": blocks, "estimates": estimates(blocks) if len(blocks)==6 else None,
              "external_feasibility": feasibility(jobs, metadata),
              "scope": "matched fixture pilot; no independent human reproduction or accepted overhead budget"}
    (OUT / "analysis.json").write_text(json.dumps(report,indent=2)+"\n")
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
    main()
