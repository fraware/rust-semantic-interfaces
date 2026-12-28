"""Freeze public upstream metadata for a bounded chronological upgrade corpus.

Read-only queries, no upstream writes. Record raw response pages; no inference
that a successful workflow means the compiler upgrade was merged.
"""
import json
import os
from pathlib import Path
import subprocess
from collections import Counter

OUT = Path("evidence-evolution")
REPO = "model-checking/kani"
WINDOW = "2026-09-01..2026-11-30"
MONTHS = ("2026-09-01..2026-09-30", "2026-10-01..2026-10-31", "2026-11-01..2026-11-30")


def api(endpoint, **fields):
    cmd = ["gh", "api", "--method", "GET", endpoint]
    for k, v in fields.items():
        cmd.extend(["-f", f"{k}={v}"])
    return json.loads(subprocess.check_output(cmd, text=True))


def collect_pages(endpoint, key, prefix, **fields):
    rows = []
    total = None
    for page in range(1, 21):
        data = api(endpoint, **fields, per_page=100, page=page)
        (OUT / f"{prefix}-page-{page}.json").write_text(json.dumps(data, indent=2) + "\n")
        if data.get("incomplete_results"):
            raise ValueError(f"{prefix}: incomplete API search")
        if total is None:
            total = data["total_count"]
        if data["total_count"] != total:
            raise ValueError(f"{prefix}: changing total")
        rows.extend(data[key])
        if len(rows) >= total:
            break
        if not data[key]:
            raise ValueError(f"{prefix}: early empty page")
    if len(rows) != total or len({r["id"] for r in rows}) != total:
        raise ValueError(f"{prefix}: incomplete or duplicate pagination")
    return rows


def main():
    OUT.mkdir(exist_ok=True)
    runs = []
    for month in MONTHS:
        rows = collect_pages(f"repos/{REPO}/actions/workflows/toolchain-upgrade.yml/runs",
                             "workflow_runs", "runs-" + month[:7], created=month)
        runs.extend(rows)
    issues = collect_pages("search/issues", "items", "failure-issues",
                          q=f'repo:{REPO} is:issue in:title "Toolchain upgrade" created:{WINDOW}',
                          sort="created", order="asc")
    prs = collect_pages("search/issues", "items", "upgrade-prs",
                       q=f'repo:{REPO} is:pr in:title "toolchain upgrade" created:{WINDOW}',
                       sort="created", order="asc")
    assert len({r["id"] for r in runs}) == len(runs)
    run_rows = [{k: r.get(k) for k in ("id", "run_attempt", "event", "status", "conclusion",
                  "created_at", "updated_at", "head_sha", "head_branch", "html_url")} for r in runs]
    # Issue and PR records are auxiliary, not the universe of attempts.
    def aux(rows):
        return [{k: r.get(k) for k in ("number", "title", "state", "created_at", "closed_at",
                                      "html_url", "body", "pull_request")} for r in rows]
    report = {"window_created_utc": WINDOW, "workflow_path": ".github/workflows/toolchain-upgrade.yml",
              "runs": run_rows, "issue_records": aux(issues), "pr_records": aux(prs),
              "run_count": len(runs), "run_attempt_counter_sum": sum(r["run_attempt"] for r in runs),
              "conclusions": dict(Counter(str(r["conclusion"]) for r in runs)),
              "events": dict(Counter(r["event"] for r in runs)),
              "limitations": ["Metadata listing is not a transition classification.",
                              "Workflow success includes skipped upgrades and issue creation.",
                              "PR title search is auxiliary; manual repairs and expired logs require separate audit.",
                              "Run attempts counter does not identify individual historical outcomes."]}
    (OUT / "upgrade-inventory.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k: v for k, v in report.items() if k not in ("runs", "issue_records", "pr_records")}, indent=2))


if __name__ == "__main__":
    main()
