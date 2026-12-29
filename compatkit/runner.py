"""Execute matched real consumer tasks on Rust toolchains and preserve raw evidence.

The consumer owns its semantic decisions. This runner only verifies an explicit,
task-specific oracle; successful compilation is never treated as proof of
semantic correctness. User-supplied commands execute locally and must be trusted.
"""

from __future__ import annotations

from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import time
from typing import Any

from .schema import Case, ContractError, Plan, Variant, canonical, read_consumer_output

_LOG_LIMIT = 1024 * 1024
_COMMIT = re.compile(r"^commit-hash:\s*([0-9a-f]{40})\s*$", re.MULTILINE)


def _sha(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def _execute(
    argv: tuple[str, ...], *,
    cwd: Path, env: dict[str, str], output: Path, timeout: int,
) -> dict[str, Any]:
    """Run argv directly, with bounded time, disk-backed logs, and process cleanup."""
    output.parent.mkdir(parents=True, exist_ok=True)
    stdout = output.with_name(output.name + ".stdout.txt")
    stderr = output.with_name(output.name + ".stderr.txt")
    start = time.monotonic()
    exit_code: int | None = None
    timed_out = False
    error: str | None = None
    with stdout.open("wb") as out, stderr.open("wb") as err:
        try:
            proc = subprocess.Popen(
                list(argv),
                cwd=cwd,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=out,
                stderr=err,
                shell=False,
                start_new_session=(os.name == "posix"),
            )
            try:
                exit_code = proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                timed_out = True
                try:
                    if os.name == "posix":
                        os.killpg(proc.pid, signal.SIGKILL)
                    else:
                        proc.kill()
                except ProcessLookupError:
                    pass
                exit_code = proc.wait()
        except OSError as exc:
            error = f"{type(exc).__name__}: {exc}"
    return {
        "argv": list(argv),
        "exit_code": exit_code,
        "duration_seconds": round(time.monotonic() - start, 3),
        "timed_out": timed_out,
        "spawn_error": error,
        "stdout": str(stdout.relative_to(output.parents[2])),
        "stderr": str(stderr.relative_to(output.parents[2])),
        "stdout_sha256": _sha(stdout),
        "stderr_sha256": _sha(stderr),
        "stdout_bytes": stdout.stat().st_size,
        "stderr_bytes": stderr.stat().st_size,
    }


def _out_path(root: Path, variant: str, step: str) -> Path:
    return root / "logs" / variant / step


def _execution_status(execution: dict[str, Any], *, build: bool) -> str | None:
    if execution["spawn_error"] is not None:
        return "build_failure" if build else "execution_failure"
    if execution["timed_out"]:
        return "timeout"
    if execution["exit_code"] != 0:
        return "build_failure" if build else "execution_failure"
    return None


def _run_case(
    plan: Plan, variant: Variant, case: Case, env: dict[str, str], root: Path,
) -> dict[str, Any]:
    result = _execute(case.argv, cwd=plan.manifest.parent, env=env,
                      output=_out_path(root, variant.id, "case-" + case.id),
                      timeout=plan.timeout_seconds)
    status = _execution_status(result, build=False)
    actual: dict[str, Any] | None = None
    unsupported: list[str] = []
    error: str | None = None
    mismatched: list[str] = []
    if status is None:
        file = root / result["stdout"]
        if result["stdout_bytes"] > _LOG_LIMIT:
            status = "protocol_error"
            error = f"stdout exceeds {_LOG_LIMIT} bytes; expected one bounded JSON object"
        else:
            try:
                actual, unsupported = read_consumer_output(file.read_bytes())
            except ContractError as exc:
                status = "protocol_error"
                error = str(exc)
    if status is None and unsupported:
        status = "coverage_gap"
        error = "consumer reported unsupported semantic decisions"
    if status is None:
        assert actual is not None
        if canonical(actual) != canonical(case.expected):
            status = "semantic_regression"
            mismatched = sorted(k for k in set(actual) | set(case.expected)
                                if k not in actual or k not in case.expected
                                or canonical(actual[k]) != canonical(case.expected[k]))
        else:
            status = "pass"
    return {
        "case": case.id,
        "status": status,
        "expected": case.expected,
        "observed": actual,
        "unsupported": unsupported,
        "mismatched_keys": mismatched,
        "error": error,
        "execution": result,
    }


def _probe_toolchain(plan: Plan, variant: Variant, env: dict[str, str], root: Path) -> dict[str, Any]:
    execution = _execute(("rustc", "-vV"), cwd=plan.manifest.parent, env=env,
                         output=_out_path(root, variant.id, "rustc-version"),
                         timeout=plan.timeout_seconds)
    status = _execution_status(execution, build=False)
    if status:
        return {"status": "toolchain_unavailable", "commit": None,
                "reason": "rustc -vV failed", "execution": execution}
    stdout = (root / execution["stdout"]).read_bytes()
    if len(stdout) > _LOG_LIMIT:
        return {"status": "toolchain_unavailable", "commit": None,
                "reason": "rustc -vV produced excessive output", "execution": execution}
    match = _COMMIT.search(stdout.decode("utf-8", "replace"))
    commit = match.group(1) if match else None
    if commit is None:
        return {"status": "toolchain_unavailable", "commit": None,
                "reason": "missing rustc commit hash in -vV", "execution": execution}
    if variant.rustc_commit is not None and commit != variant.rustc_commit:
        return {"status": "toolchain_mismatch", "commit": commit,
                "reason": f"expected {variant.rustc_commit}, got {commit}",
                "execution": execution}
    return {"status": "pass", "commit": commit,
            "reason": None, "execution": execution}


def _snapshot_inputs(plan: Plan) -> list[dict[str, Any]]:
    """Compute actual source hashes before the first compiler command.

    The declared inventory is not interpreted as a complete dependency graph.
    A wrong user-specified SHA is a setup failure, never an accepted proof.
    """
    items = []
    for item in plan.inputs:
        file = (plan.manifest.parent / item.path).resolve(strict=True)
        digest = _sha(file)
        if item.sha256 is not None and digest != item.sha256:
            raise ContractError(
                f"source input {item.path}: declared sha256 {item.sha256} "
                f"does not match actual {digest}"
            )
        items.append({"path": item.path, "sha256": digest,
                      "expected_sha256": item.sha256})
    return items


def _changed_inputs(plan: Plan, snapshot: list[dict[str, Any]]) -> list[str]:
    """Flag declared inputs modified or deleted by either consumer variant."""
    changed = []
    for entry in snapshot:
        try:
            file = (plan.manifest.parent / entry["path"]).resolve(strict=True)
            actual = _sha(file)
            if actual != entry["sha256"]:
                changed.append(entry["path"])
        except (OSError, ValueError):
            changed.append(entry["path"])
    return changed


def run(plan: Plan, root: Path) -> dict[str, Any]:
    """Execute frozen cases and verify declared sources did not drift."""
    inputs = _snapshot_inputs(plan)
    original_manifest = plan.manifest.read_bytes()
    if hashlib.sha256(original_manifest).hexdigest() != plan.digest:
        raise ContractError("manifest changed after it was validated")
    root = root.resolve()
    root.mkdir(parents=True, exist_ok=False)
    (root / "manifest.json").write_bytes(original_manifest)
    records: list[dict[str, Any]] = []
    for variant in plan.variants:
        env = os.environ.copy()
        env["RUSTUP_TOOLCHAIN"] = variant.toolchain
        probe = _probe_toolchain(plan, variant, env, root)
        record: dict[str, Any] = {
            "id": variant.id,
            "toolchain": variant.toolchain,
            "expected_rustc_commit": variant.rustc_commit,
            "probe": probe,
            "build": None,
            "cases": [],
        }
        drift_before = _changed_inputs(plan, inputs)
        blockage = ("input_changed" if drift_before else
                    None if probe["status"] == "pass" else probe["status"])
        if blockage is None and plan.build is not None:
            build = _execute(plan.build, cwd=plan.manifest.parent, env=env,
                             output=_out_path(root, variant.id, "build"),
                             timeout=plan.timeout_seconds)
            record["build"] = build
            blockage = _execution_status(build, build=True)
        for case in plan.cases:
            if blockage is not None:
                record["cases"].append({
                    "case": case.id,
                    "status": "blocked",
                    "blocked_by": blockage,
                    "expected": case.expected,
                    "observed": None,
                    "unsupported": [],
                    "execution": None,
                })
            else:
                record["cases"].append(_run_case(plan, variant, case, env, root))
        drift_after = _changed_inputs(plan, inputs)
        record["changed_inputs"] = sorted(set(drift_before) | set(drift_after))
        record["status"] = (
            "input_changed" if record["changed_inputs"] else
            blockage if blockage is not None else
            "pass" if all(c["status"] == "pass" for c in record["cases"]) else "fail"
        )
        records.append(record)
    by_case: list[dict[str, Any]] = []
    for index, case in enumerate(plan.cases):
        values = [variant["cases"][index] for variant in records]
        ready = all(x["observed"] is not None and not x["unsupported"] for x in values)
        if not ready:
            comparison = "inconclusive"
        elif len({canonical(x["observed"]) for x in values}) == 1:
            comparison = "same_observed"
        else:
            comparison = "different_observed"
        by_case.append({"case": case.id, "comparison": comparison,
                        "statuses": {r["id"]: v["status"] for r, v in zip(records, values)}})
    counts = dict(sorted(Counter(
        c["status"] for r in records for c in r["cases"]
    ).items()))
    manifest_changed = hashlib.sha256(plan.manifest.read_bytes()).hexdigest() != plan.digest
    success = not manifest_changed and all(r["status"] == "pass" for r in records)
    warnings = []
    if not inputs:
        warnings.append("No source inputs were declared; the manifest alone does not pin consumer code.")
    if any(v.rustc_commit is None for v in plan.variants):
        warnings.append("At least one Rust compiler commit is unpinned; a label such as stable is mutable.")
    if len({r["probe"]["commit"] for r in records}) < len(records):
        warnings.append("Some variants resolve to the same Rust compiler commit; this is not cross-version evidence.")
    report: dict[str, Any] = {
        "schema_version": 1,
        "tool": "rust-semantic-compatibility-kit",
        "project": plan.project,
        "manifest_sha256": plan.digest,
        "manifest_path": str(plan.manifest),
        "manifest_changed": manifest_changed,
        "declared_inputs": inputs,
        "status": "pass" if success else "fail",
        "counts": counts,
        "warnings": warnings,
        "variants": records,
        "comparisons": by_case,
        "interpretation": (
            "Task-relative consumer oracle checks. A pass establishes agreement only "
            "on the registered cases, not Rust/compiler soundness or avoided maintenance work."
        ),
    }
    write_report(root, report)
    return report


def write_report(root: Path, report: dict[str, Any]) -> None:
    """Write JSON and a concise human-readable report after raw logs exist."""
    data = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    tmp = root / "report.json.tmp"
    tmp.write_text(data, encoding="utf-8")
    tmp.replace(root / "report.json")
    lines = [
        f"# Compatibility report: {report['project']}",
        "",
        f"**Result:** {report['status'].upper()}",
        "",
        f"Manifest SHA-256: `{report['manifest_sha256']}`",
        "",
        "| Variant | Rust toolchain | Observed compiler SHA | Outcome |",
        "|---|---|---|---|",
    ]
    for v in report["variants"]:
        lines.append(
            f"| {v['id']} | {v['toolchain']} | {v['probe']['commit'] or 'unavailable'} "
            f"| {v['status']} |"
        )
    if report["declared_inputs"]:
        lines += ["", "## Declared source inputs", "",
                  "| Source | SHA-256 |", "|---|---|"]
        for item in report["declared_inputs"]:
            lines.append(f"| {item['path']} | `{item['sha256']}` |")
    lines += ["", "| Case | " + " | ".join(v["id"] for v in report["variants"])
              + " | Cross-variant observation |",
              "|---|" + "---|" * (len(report["variants"]) + 1)]
    for case in report["comparisons"]:
        lines.append(
            "| " + case["case"] + " | "
            + " | ".join(case["statuses"][v["id"]] for v in report["variants"])
            + " | " + case["comparison"] + " |"
        )
    if report["manifest_changed"]:
        lines += ["", "**ERROR:** the manifest changed after validation; this run is rejected."]
    if report["warnings"]:
        lines += ["", "## Limitations", ""]
        lines += ["- " + warning for warning in report["warnings"]]
    failures = [
        (v["id"], c) for v in report["variants"]
        for c in v["cases"] if c["status"] != "pass"
    ]
    if any(v.get("changed_inputs") for v in report["variants"]):
        lines += ["", "## Input integrity failures", ""]
        for variant in report["variants"]:
            if variant.get("changed_inputs"):
                lines.append(
                    f"- **{variant['id']}:** declared input changed: "
                    + ", ".join(variant["changed_inputs"])
                )
    if failures:
        lines += ["", "## Failures and gaps", ""]
        for variant, case in failures:
            problem = (case.get("error") or case.get("blocked_by")
                       or ", ".join(case.get("mismatched_keys", [])) or case["status"])
            lines.append(f"- **{variant}/{case['case']}:** {case['status']} — {problem}")
    for variant, case in failures:
        if case["status"] == "semantic_regression":
            for key in case["mismatched_keys"]:
                def display(values):
                    if key not in values:
                        return "(missing)"
                    value = json.dumps(values[key], ensure_ascii=False, sort_keys=True)
                    return value if len(value) <= 160 else value[:157] + "..."
                lines.extend(["", "    " + variant + "/" + case["case"] + " " + json.dumps(key),
                              "    expected " + display(case["expected"]),
                              "    observed " + display(case["observed"])])
    lines += ["", "## Interpretation", "", report["interpretation"], "",
              "Full command outputs, exit codes, exact decisions, and SHA-256 digests are in report.json and logs/.", ""]
    (root / "report.md").write_text("\n".join(lines), encoding="utf-8")
