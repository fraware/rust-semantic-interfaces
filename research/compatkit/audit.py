"""Read-only integrity and semantic-result replay of a compatibility-kit report.

This verifier does not rerun compiler commands and does not import the
runner's classification functions. It independently checks preserved
manifest bytes, all executable logs and reported input/output decisions.

SHA-256 matching provides artifact integrity relative to the stored report,
not an authenticity signature: an attacker able to rewrite all files can
replace both the evidence and its reported checksums.
"""

from __future__ import annotations

from collections import Counter
import hashlib
import json
from pathlib import Path
import re
from typing import Any

from .schema import ContractError, canonical, load_json, read_consumer_output

_COMMIT = re.compile(r"^commit-hash:\s*([0-9a-f]{40})\s*$", re.MULTILINE)
_LIMIT = 1024 * 1024


class EvidenceError(ValueError):
    """Preserved evidence fails its independent replay contract."""


def _digest(file: Path) -> str:
    h = hashlib.sha256()
    with file.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _get(root: Path, relative: str) -> Path:
    if not isinstance(relative, str) or not relative:
        raise EvidenceError("evidence log path missing")
    try:
        candidate = (root / relative).resolve(strict=True)
    except OSError as exc:
        raise EvidenceError(f"missing evidence log {relative}: {exc}") from exc
    if not candidate.is_relative_to(root) or not candidate.is_file():
        raise EvidenceError(f"unsafe or missing evidence log: {relative}")
    return candidate


def _dictionary(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise EvidenceError(f"{label} must be a JSON object")
    return value


def _read(root: Path, path: str) -> dict[str, Any]:
    try:
        return _dictionary(load_json(_get(root, path).read_bytes()), path)
    except ContractError as exc:
        raise EvidenceError(f"{path}: {exc}") from exc


def _exec(root: Path, record: Any, variant: str, step: str) -> bytes:
    """Verify exact original stdout and stderr logs for one process."""
    data = _dictionary(record, f"{variant}/{step} process record")
    base = f"logs/{variant}/{step}"
    for suffix in ("stdout", "stderr"):
        key = f"{suffix}"
        expected = base + f".{suffix}.txt"
        if data.get(key) != expected:
            raise EvidenceError(f"{variant}/{step}: altered log path {key}")
        source = _get(root, expected)
        if data.get(f"{key}_sha256") != _digest(source):
            raise EvidenceError(f"{variant}/{step}: {key} SHA-256 mismatch")
        if data.get(f"{key}_bytes") != source.stat().st_size:
            raise EvidenceError(f"{variant}/{step}: {key} byte count mismatch")
    if not isinstance(data.get("argv"), list) or not data["argv"]:
        raise EvidenceError(f"{variant}/{step}: invalid argv record")
    if type(data.get("timed_out")) is not bool:
        raise EvidenceError(f"{variant}/{step}: invalid timeout record")
    if data.get("spawn_error") is not None and not isinstance(data["spawn_error"], str):
        raise EvidenceError(f"{variant}/{step}: invalid spawn error")
    code = data.get("exit_code")
    if data.get("spawn_error") is None:
        if type(code) is not int:
            raise EvidenceError(f"{variant}/{step}: missing or invalid process exit code")
    elif code is not None or data["timed_out"]:
        raise EvidenceError(f"{variant}/{step}: inconsistent process launch record")
    stdout = _get(root, base + ".stdout.txt")
    if stdout.stat().st_size > _LIMIT:
        return b""
    return stdout.read_bytes()


def _execution_failure(value: dict[str, Any], is_build: bool) -> str | None:
    if value.get("spawn_error") is not None:
        return "build_failure" if is_build else "execution_failure"
    if value.get("timed_out"):
        return "timeout"
    if value.get("exit_code") != 0:
        return "build_failure" if is_build else "execution_failure"
    return None


def _case(
    root: Path,
    variant: str,
    expected_case: dict[str, Any],
    actual_case: dict[str, Any],
) -> dict[str, Any]:
    ident = expected_case["id"]
    if actual_case.get("case") != ident:
        raise EvidenceError(f"{variant}: selected case identity changed")
    if canonical(actual_case.get("expected")) != canonical(expected_case["expected"]["decisions"]):
        raise EvidenceError(f"{variant}/{ident}: expected oracle changed")
    execution = _dictionary(actual_case.get("execution"), f"{variant}/{ident}")
    if execution.get("argv") != expected_case.get("argv"):
        raise EvidenceError(f"{variant}/{ident}: executed command differs from manifest")
    raw = _exec(root, execution, variant, "case-" + ident)
    status = _execution_failure(execution, is_build=False)
    observed = None
    unsupported: list[str] = []
    if status is None:
        if execution["stdout_bytes"] > _LIMIT:
            status = "protocol_error"
        else:
            try:
                observed, unsupported = read_consumer_output(raw)
            except ContractError:
                status = "protocol_error"
    if status is None and unsupported:
        status = "coverage_gap"
    if status is None:
        status = ("pass" if canonical(observed) ==
                  canonical(expected_case["expected"]["decisions"])
                  else "semantic_regression")
    if actual_case.get("status") != status:
        raise EvidenceError(f"{variant}/{ident}: case status differs from original log: {status}")
    if canonical(actual_case.get("observed")) != canonical(observed):
        raise EvidenceError(f"{variant}/{ident}: recorded decisions differ from raw output")
    mismatches = []
    if status == "semantic_regression":
        oracle = expected_case["expected"]["decisions"]
        mismatches = sorted(key for key in oracle.keys() | observed.keys()
                            if key not in oracle or key not in observed
                            or canonical(oracle[key]) != canonical(observed[key]))
    if actual_case.get("mismatched_keys") != mismatches:
        raise EvidenceError(f"{variant}/{ident}: changed decision keys disagree with raw output")
    if actual_case.get("unsupported") != unsupported:
        raise EvidenceError(f"{variant}/{ident}: unsupported keys differ from raw output")
    return {"case": ident, "status": status, "observed": observed,
            "unsupported": unsupported}


def verify_evidence(directory: Path) -> dict[str, Any]:
    """Independently replay an unmodified report directory, then return a digest summary."""
    root = directory.resolve(strict=True)
    if not root.is_dir():
        raise EvidenceError("report path must be a directory")
    report = _read(root, "report.json")
    original_manifest = _get(root, "manifest.json")
    if _digest(original_manifest) != report.get("manifest_sha256"):
        raise EvidenceError("original manifest SHA-256 differs from report")
    try:
        manifest = _dictionary(load_json(original_manifest.read_bytes()), "manifest")
    except ContractError as exc:
        raise EvidenceError(f"invalid archived manifest: {exc}") from exc
    if any(type(obj.get("schema_version")) is not int or obj["schema_version"] != 1
           for obj in (manifest, report)):
        raise EvidenceError("unsupported report or manifest schema")
    if report.get("project") != manifest.get("project"):
        raise EvidenceError("manifest project identity changed")
    variants = manifest.get("variants")
    cases = manifest.get("cases")
    reports = report.get("variants")
    if (not isinstance(variants, list) or not isinstance(cases, list)
            or not isinstance(reports, list)
            or not (2 <= len(variants) <= 8) or len(variants) != len(reports)
            or not (1 <= len(cases) <= 128)):
        raise EvidenceError("report changed registered variant or case counts")
    actual_input_paths = manifest.get("inputs", [])
    inputs = report.get("declared_inputs")
    if not isinstance(actual_input_paths, list) or not isinstance(inputs, list):
        raise EvidenceError("declared input inventory missing")
    for item in actual_input_paths + inputs:
        _dictionary(item, "declared input")
    if [v.get("path") for v in actual_input_paths] != [v.get("path") for v in inputs]:
        raise EvidenceError("declared source path identities differ")
    for item, logged in zip(actual_input_paths, inputs, strict=True):
        if logged.get("expected_sha256") != item.get("sha256"):
            raise EvidenceError("declared source SHA-256 pin changed")
        digest = logged.get("sha256")
        if item.get("sha256") is not None and digest != item["sha256"]:
            raise EvidenceError("observed source digest differs from manifest pin")
        if not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest):
            raise EvidenceError("source file SHA-256 observation absent")
    finished: list[dict[str, Any]] = []
    verified_logs = 0
    for target, evidence in zip(variants, reports, strict=True):
        ident = target["id"]
        if (evidence.get("id") != ident
                or evidence.get("toolchain") != target.get("toolchain")
                or evidence.get("expected_rustc_commit") != target.get("rustc_commit")):
            raise EvidenceError("variant identity, compiler channel or pin changed")
        probe = _dictionary(evidence.get("probe"), f"{ident} toolchain probe")
        probe_exec = _dictionary(probe.get("execution"), f"{ident} rustc process")
        if probe_exec.get("argv") != ["rustc", "-vV"]:
            raise EvidenceError(f"{ident}: unexpected Rust compiler probe command")
        raw_version = _exec(root, probe_exec, ident, "rustc-version")
        verified_logs += 2
        if _execution_failure(probe_exec, False) is not None:
            probed, commit = "toolchain_unavailable", None
        else:
            match = _COMMIT.search(raw_version.decode("utf-8", "replace"))
            commit = match.group(1) if match else None
            if commit is None:
                probed = "toolchain_unavailable"
            elif target.get("rustc_commit") is not None and target["rustc_commit"] != commit:
                probed = "toolchain_mismatch"
            else:
                probed = "pass"
        if probe.get("status") != probed or probe.get("commit") != commit:
            raise EvidenceError(f"{ident}: Rust compiler identity/status disagrees with raw -vV")
        blockage = None if probed == "pass" else probed
        build = evidence.get("build")
        if build is not None:
            if manifest.get("build") is None:
                raise EvidenceError("unexpected build not registered in manifest")
            if build.get("argv") != manifest["build"]:
                raise EvidenceError("actual build argv differs from manifest")
            _exec(root, build, ident, "build")
            verified_logs += 2
            blockage = _execution_failure(build, True) or blockage
        elif manifest.get("build") is not None and blockage is None:
            raise EvidenceError(f"{ident}: registered build not executed")
        results = evidence.get("cases")
        if not isinstance(results, list) or len(results) != len(cases):
            raise EvidenceError(f"{ident}: missing case observations")
        reported_changed = evidence.get("changed_inputs", [])
        if (not isinstance(reported_changed, list)
                or any(name not in [p["path"] for p in inputs] for name in reported_changed)):
            raise EvidenceError(f"{ident}: invalid changed-source indicator")
        if (blockage is None and reported_changed
                and all(r.get("status") == "blocked"
                        and r.get("blocked_by") == "input_changed" for r in results)):
            # We can verify this report is internally consistent, but archived
            # source hashes do not independently attest deleted/mutated files.
            blockage = "input_changed"
        checked = []
        for case, record in zip(cases, results, strict=True):
            if blockage is not None:
                if (record.get("status") != "blocked" or record.get("blocked_by") != blockage
                        or record.get("case") != case.get("id")
                        or record.get("execution") is not None):
                    raise EvidenceError(f"{ident}/{case.get('id')}: wrong blocked-case status")
                checked.append({"case": case["id"], "status": "blocked",
                                "observed": None, "unsupported": []})
            else:
                checked.append(_case(root, ident, case, record))
                verified_logs += 2
        changed = reported_changed
        derived = ("input_changed" if changed else blockage if blockage is not None
                   else "pass" if all(c["status"] == "pass" for c in checked) else "fail")
        if evidence.get("status") != derived:
            raise EvidenceError(f"{ident}: variant status disagrees with raw evidence")
        finished.append({"id": ident, "status": derived, "cases": checked})
    counts = dict(sorted(Counter(
        c["status"] for variant in finished for c in variant["cases"]
    ).items()))
    if canonical(report.get("counts")) != canonical(counts):
        raise EvidenceError("aggregate case outcome counts disagree with underlying records")
    if type(report.get("manifest_changed")) is not bool:
        raise EvidenceError("missing manifest-change validity flag")
    overall = ("pass" if not report["manifest_changed"] and
               all(v["status"] == "pass" for v in finished) else "fail")
    if report.get("status") != overall:
        raise EvidenceError("overall compatibility status disagrees with underlying evidence")
    comparisons = report.get("comparisons")
    if not isinstance(comparisons, list) or len(comparisons) != len(cases):
        raise EvidenceError("cross-variant comparison table missing")
    for index, (case, comparison) in enumerate(zip(cases, comparisons, strict=True)):
        rows = [v["cases"][index] for v in finished]
        if all(r["observed"] is not None and not r["unsupported"] for r in rows):
            value = ("same_observed" if len({canonical(r["observed"]) for r in rows}) == 1
                     else "different_observed")
        else:
            value = "inconclusive"
        if (comparison.get("case") != case["id"]
                or comparison.get("comparison") != value
                or comparison.get("statuses") != {
                    v["id"]: v["cases"][index]["status"] for v in finished
                }):
            raise EvidenceError(f"{case['id']}: incorrect cross-variant comparison")
    return {
        "verified": True,
        "project": report["project"],
        "result": overall,
        "report_sha256": _digest(_get(root, "report.json")),
        "manifest_sha256": _digest(original_manifest),
        "raw_logs_checked": verified_logs,
        "case_outcomes_checked": sum(len(v["cases"]) for v in finished),
        "counts": counts,
        "limitations": [
            "Evidence verification does not rerun Rust/compiler processes.",
            "Raw source contents are not copied; declared source hashes cannot independently attest source authorship.",
            "Checksums detect inconsistent artifacts, not deliberate rewriting of an entire evidence bundle.",
        ],
    }
