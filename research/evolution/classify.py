"""Classify frozen upstream run records using job steps and available log excerpts.

Missing logs stay missing; a successful CI conclusion is not an accepted upgrade.
No upstream writes. Raw run inventory is digest-pinned; exact public job metadata
is saved, log excerpts include hash of downloaded job log (not the log itself).
"""
import base64
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import zipfile

DIGEST = "0126451ac1428b916b9de011890376cca8e79c22bd1cee0031796b87f1adfedc"
REPO = "model-checking/kani"
OUT = Path("evidence-classification")


def call(path, timeout=40):
    try:
        p = subprocess.run(["gh", "api", "--method", "GET", path],
                           capture_output=True, timeout=timeout, check=False)
        if p.returncode:
            return None, p.stderr.decode(errors="replace")[:500]
        return p.stdout, None
    except subprocess.TimeoutExpired:
        return None, "request timeout"


def get_json(path):
    raw, error = call(path)
    return (json.loads(raw), None) if raw is not None else (None, error)


def get_pin(head):
    data, error = get_json(f"repos/{REPO}/contents/rust-toolchain.toml?ref={head}")
    if error:
        return {"error": error}
    source = base64.b64decode(data["content"]).decode()
    m = re.search(r'^channel\s*=\s*"nightly-(\d{4}-\d{2}-\d{2})"', source, re.M)
    return {"blob": data["sha"], "nightly": m.group(1) if m else None, "source": source}


def linked_issues(issues):
    mapping = {}
    for i in issues:
        for run in set(re.findall(r"model-checking/kani/actions/runs/(\d+)", i.get("body") or "")):
            mapping.setdefault(int(run), []).append(i["number"])
    return mapping


def classify(run, pins, issue_links):
    rid = run["id"]
    result = {"run": run, "head_toolchain": pins[run["head_sha"]],
              "linked_failure_issues": issue_links.get(rid, [])}
    jobs, error = get_json(f"repos/{REPO}/actions/runs/{rid}/jobs?per_page=100")
    if error:
        return {**result, "category": "jobs-unavailable", "jobs_error": error}
    (OUT / f"jobs-{rid}.json").write_text(json.dumps(jobs, indent=2) + "\n")
    if jobs["total_count"] != len(jobs["jobs"]):
        return {**result, "category": "jobs-incomplete"}
    matches = [j for j in jobs["jobs"] if j["name"] == "create-toolchain-pr"]
    if len(matches) != 1:
        return {**result, "category": "unexpected-job-layout"}
    j = matches[0]
    steps = {s["name"]: s["conclusion"] for s in j["steps"]}
    result["steps"] = steps
    log, error = call(f"repos/{REPO}/actions/jobs/{j['id']}/logs", timeout=60)
    if log is not None:
        text = log.decode(errors="replace")
        excerpt = [l for l in text.splitlines() if re.search(
            r"Start upgrade|^- current:|^- next:|\s- current:|\s- next:|Skip update: Found existing|"
            r"current_toolchain_(date|hash)=|next_toolchain_(date|hash)=|next_step=(create_issue|create_pr|none)",
            l)]
        # Exclude echoed shell source when deciding; marker lines carry actual values.
        body = "\n".join(excerpt)
        result["log"] = {"status": "retrieved", "sha256": hashlib.sha256(log).hexdigest(),
                         "bytes": len(log), "excerpt": excerpt[:250]}
        result["logged_current"] = re.findall(r"- current:\s*(\d{4}-\d{2}-\d{2})\b", body)
        result["logged_next"] = re.findall(r"- next:\s*(\d{4}-\d{2}-\d{2})\b", body)
        # Exact terminal marker, not echoed command in shell script.
        skip_issue = any(l.rstrip().endswith("Skip update: Found existing issue") for l in excerpt)
        skip_branch = any(l.rstrip().endswith("Skip update: Found existing branch") for l in excerpt)
    else:
        result["log"] = {"status": "unavailable", "error": error}
        skip_issue = skip_branch = False
    if run["conclusion"] == "cancelled":
        category = "cancelled"
    elif result["linked_failure_issues"]:
        category = "failure-issue-linked"
    elif steps.get("Create Issue") == "success":
        category = "issue-step-succeeded-unlinked"
    elif steps.get("Create Pull Request") == "success":
        category = "pr-step-succeeded"
    elif skip_issue and not skip_branch:
        category = "skipped-existing-issue"
    elif skip_branch and not skip_issue:
        category = "skipped-existing-branch"
    elif steps.get("Update toolchain config") == "failure":
        category = "update-step-failed"
    elif steps.get("Update toolchain config") == "success":
        category = "update-succeeded-no-action-unresolved"
    else:
        category = "other-unresolved"
    result["category"] = category
    return result


def main(archive):
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == DIGEST
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        members = [n for n in z.namelist() if Path(n).name == "upgrade-inventory.json"]
        assert len(members) == 1
        data = json.loads(z.read(members[0]))
    runs = data["runs"]
    assert len(runs) == 91 and len({r["id"] for r in runs}) == 91
    OUT.mkdir(exist_ok=True)
    heads = sorted({r["head_sha"] for r in runs})
    with ThreadPoolExecutor(max_workers=4) as pool:
        pins = dict(zip(heads, pool.map(get_pin, heads), strict=True))
        links = linked_issues(data["issue_records"])
        rows = list(pool.map(lambda r: classify(r, pins, links), runs))
    summary = {"window_created_utc": data["window_created_utc"], "runs": len(rows),
               "categories": dict(Counter(r["category"] for r in rows)),
               "log_status": dict(Counter(r.get("log", {}).get("status", "not-requested") for r in rows)),
               "head_pin_records": len(pins), "head_pin_resolved": sum(bool(v.get("nightly")) for v in pins.values()),
               "linked_failure_issues": sum(bool(r["linked_failure_issues"]) for r in rows),
               "limits": ["Categories are workflow actions, not merged-upgrade outcomes.",
                          "Next stage reconstruct distinct transitions and manual repair diffs.",
                          "Log excerpts are diagnostic evidence, not full raw logs."]}
    (OUT / "classification.json").write_text(json.dumps({"summary": summary, "rows": rows}, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
