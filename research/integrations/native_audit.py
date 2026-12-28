"""Independent replay of original Clippy and Kani native output embedded in kit logs.

This verifier does not import either consumer adapter or the compatibility-kit
runner. The kit's own 'verify' operation must also pass to establish manifest,
compiler, command and original-file digest consistency.

It validates the *native tool decision*, not arbitrary Rust source correctness,
and original ZIP authenticity still depends on exact artifact checksums.
"""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
import re
import sys
from typing import Any

CLIPPY = re.compile(r"clippy::[a-z][a-z0-9_]*\Z")
ANSI = re.compile(r"\x1b\[[0-9;]*m")
HARNESS = re.compile(r"^\s*Checking harness\s+([^\n]+?)\.\.\.\s*$", re.MULTILINE)
VERDICT = re.compile(r"\bVERIFICATION\s*:\s*-\s*(SUCCESSFUL|FAILED)\b")
PROPERTY = re.compile(r"^\s*Check\s+[0-9]+\s*:", re.MULTILINE)
RESULT = re.compile(r"\bStatus\s*:\s*(SUCCESS|FAILURE)\b")

KANI_CASES = {
    "same_trait_foo": ("check_stub_trait_a_foo", "83f4f74cbb13282c4353ba4413275dce918f98f2"),
    "same_trait_bar": ("check_stub_trait_a_bar", "83f4f74cbb13282c4353ba4413275dce918f98f2"),
    "other_trait_bar": ("check_stub_trait_b_bar", "83f4f74cbb13282c4353ba4413275dce918f98f2"),
    "supertrait": ("check_stub_supertrait_method", "3793e0adc18fc1ffee50ed43df95f1e7b4c7aceb"),
    "method_generics": ("harness", "1a817f3d8c0eb66a4f0b314ce8e739d70bacc69f"),
    "trait_contract": ("generic_contract", "7d5bc32215481d0247e236ef79de4da978aea991"),
    "wrong_assertion": ("check_stub_trait_a_foo", None),
}


class NativeEvidenceError(ValueError):
    """Native tool output does not support a claimed semantic decision."""


def extract_clippy_native(stderr: str, lint: str) -> dict[str, Any]:
    """Independently recover unique Clippy source-site decisions."""
    return _decisions(lint, _sites(stderr, lint))


def _decisions(lint, sites):
    return {f"{lint}.present": bool(sites), f"{lint}.count": len(sites)}


def _registered_lint(argv: Any) -> str:
    """Read the selected lint from the core-verified probe invocation."""
    if (isinstance(argv, list) and all(isinstance(arg, str) for arg in argv)
            and len(argv) in (3, 4) and Path(argv[1]).name == "probe.py"):
        if len(argv) == 3 and argv[2] in ("bad", "good"):
            return "clippy::len_zero"
        if len(argv) == 4 and Path(argv[2]).name == "Cargo.toml" and CLIPPY.fullmatch(argv[3]):
            return argv[3]
    raise NativeEvidenceError("unknown Clippy probe invocation")


def _available(stderr: str, code: str) -> bool:
    """Check individual lint rows in the archived driver help independently."""
    first, sep, rest = stderr.partition("\n")
    prefix = "CLIPPY_REGISTRY "
    if not sep or not first.startswith(prefix) or prefix in rest:
        raise NativeEvidenceError("missing or ambiguous driver output")
    registry = json.loads(first[len(prefix):])
    if not isinstance(registry, str):
        raise NativeEvidenceError("invalid driver output")
    names = re.findall(r"(?m)^[ \t]*(clippy::[a-z0-9_-]+)[ \t]+"
                       r"(?:allow|warn|deny|forbid)[ \t]+\S", registry)
    normalized = {name.replace("-", "_") for name in names}
    if "clippy::len_zero" not in normalized:
        raise NativeEvidenceError("unrecognized lint registry")
    return code in normalized


def _sites(stderr: str, lint: str) -> set[tuple[str, str, int, int]]:
    """Retain package and primary location for diagnosis across compiler pins."""
    if not CLIPPY.fullmatch(lint):
        raise NativeEvidenceError("invalid or unregistered Clippy lint identifier")
    if "CARGO_CLIPPY_EXIT 0\n" not in stderr:
        raise NativeEvidenceError("native Cargo Clippy did not report exit zero")
    begin = "CARGO_CLIPPY_NATIVE_STDOUT_BEGIN\n"
    end = "CARGO_CLIPPY_NATIVE_STDERR_BEGIN\n"
    if stderr.count(begin) != 1 or stderr.count(end) != 1:
        raise NativeEvidenceError("native Cargo output boundaries missing or ambiguous")
    original = stderr.split(begin, 1)[1].split(end, 1)[0]
    entries = []
    completed = []
    compiler_artifacts = 0
    for line in original.splitlines():
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except (json.JSONDecodeError, TypeError) as exc:
            raise NativeEvidenceError("native Cargo output is not valid JSON lines") from exc
        if not isinstance(event, dict):
            raise NativeEvidenceError("Cargo JSON event is not an object")
        if event.get("reason") == "build-finished":
            completed.append(event.get("success"))
        elif event.get("reason") == "compiler-artifact":
            compiler_artifacts += 1
        elif event.get("reason") == "compiler-message":
            diagnostic = event.get("message")
            if not isinstance(diagnostic, dict):
                raise NativeEvidenceError("native Cargo message is malformed")
            if diagnostic.get("level") == "error":
                raise NativeEvidenceError("native compiler reported an error")
            package = event.get("package_id")
            if not isinstance(package, str) or not package:
                raise NativeEvidenceError("native diagnostic lacks package identity")
            entries.append((package, diagnostic))
    if len(completed) != 1 or completed[0] is not True or compiler_artifacts < 1:
        raise NativeEvidenceError("native Cargo compilation incomplete")
    unique: set[tuple[str, str, int, int]] = set()
    for package, diagnostic in entries:
        code = diagnostic.get("code")
        if not isinstance(code, dict) or code.get("code") != lint:
            continue
        spans = diagnostic.get("spans")
        if not isinstance(spans, list):
            raise NativeEvidenceError("selected lint has no native spans")
        primary = [s for s in spans if isinstance(s, dict) and s.get("is_primary") is True]
        if len(primary) != 1:
            raise NativeEvidenceError("selected lint lacks a unique primary location")
        site = primary[0]
        filename, line, column = site.get("file_name"), site.get("line_start"), site.get("column_start")
        if (not isinstance(filename, str) or not filename
                or type(line) is not int or line < 1
                or type(column) is not int or column < 1):
            raise NativeEvidenceError("invalid primary native diagnostic location")
        unique.add((package, filename, line, column))
    return unique


def extract_kani_native(stderr: str, case_id: str) -> dict[str, Any]:
    """Independently validate one original named Kani+CBMC native proof."""
    if case_id not in KANI_CASES:
        raise NativeEvidenceError(f"unknown pinned upstream Kani proof {case_id}")
    harness, source_sha = KANI_CASES[case_id]
    header = re.search(r"^KANI_NATIVE_COMMAND (.+)$", stderr, re.MULTILINE)
    if not header:
        raise NativeEvidenceError("native Kani CLI identity missing")
    try:
        argv = ast.literal_eval(header.group(1))
    except (ValueError, SyntaxError) as exc:
        raise NativeEvidenceError("native Kani command metadata malformed") from exc
    if not isinstance(argv, list) or not argv or "--exact" not in argv:
        raise NativeEvidenceError("Kani did not select an exact single proof harness")
    try:
        index = argv.index("--harness")
    except ValueError as exc:
        raise NativeEvidenceError("native Kani command has no harness selector") from exc
    if index + 1 >= len(argv) or argv[index + 1] != harness:
        raise NativeEvidenceError("native Kani harness differs from registered upstream case")
    if stderr.count("KANI_NATIVE_EXIT ") != 1:
        raise NativeEvidenceError("native Kani exit status missing or ambiguous")
    status = re.search(r"^KANI_NATIVE_EXIT (-?[0-9]+)$", stderr, re.MULTILINE)
    if status is None:
        raise NativeEvidenceError("invalid native Kani exit status")
    exit_code = int(status.group(1))
    sha = re.search(r"^KANI_SOURCE_BLOB (\S+)$", stderr, re.MULTILINE)
    if not sha:
        raise NativeEvidenceError("Kani fixture identity missing")
    source = sha.group(1)
    if source_sha is not None and source != source_sha:
        raise NativeEvidenceError("original upstream Kani regression fixture changed")
    if source_sha is None and not re.fullmatch(r"[a-f0-9]{64}", source):
        raise NativeEvidenceError("intentionally false fixture lacks SHA-256 provenance")
    marker = "KANI_NATIVE_OUTPUT_BEGIN\n"
    if stderr.count(marker) != 1:
        raise NativeEvidenceError("native Kani proof body missing or ambiguous")
    output = ANSI.sub("", stderr.split(marker, 1)[1])
    if any(v in output for v in ("internal compiler error", "thread 'rustc' panicked", "TIMEOUT:")):
        raise NativeEvidenceError("Kani compiler crash or timeout in native evidence")
    named = HARNESS.findall(output)
    if len(named) != 1 or named[0].split("::")[-1] != harness:
        raise NativeEvidenceError("Kani native output contains wrong or multiple harnesses")
    matches = VERDICT.findall(output)
    if len(matches) != 1 or not PROPERTY.search(output):
        raise NativeEvidenceError("missing a unique Kani verdict and nonempty property checks")
    checked = RESULT.findall(output)
    if not checked:
        raise NativeEvidenceError("native Kani output has no individual result status")
    verdict = matches[0]
    failed = "FAILURE" in checked
    if verdict == "SUCCESSFUL" and (exit_code != 0 or failed):
        raise NativeEvidenceError("native successful proof contradicts checked properties")
    if verdict == "FAILED" and (exit_code == 0 or not failed):
        raise NativeEvidenceError("native failed proof lacks a failed property and failure exit")
    if case_id == "wrong_assertion" and verdict != "FAILED":
        raise NativeEvidenceError("intentionally false Kani assertion was not refuted")
    if case_id != "wrong_assertion" and verdict != "SUCCESSFUL":
        raise NativeEvidenceError("registered positive Kani proof did not verify")
    return {"kani.verification": verdict, "kani.failed_property_present": failed}


def native_replay(kind: str, directory: Path) -> dict[str, Any]:
    """Verify every native tool output against its archived adapter decision."""
    if kind not in {"clippy", "kani"}:
        raise NativeEvidenceError("unknown native consumer")
    root = directory.resolve(strict=True)
    report_file = root / "report.json"
    try:
        report = json.loads(report_file.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise NativeEvidenceError("missing or malformed report.json") from exc
    if report.get("schema_version") != 1 or not isinstance(report.get("variants"), list):
        raise NativeEvidenceError("invalid compatibility-kit report")
    findings = []
    verified = 0
    for variant in report["variants"]:
        if not isinstance(variant, dict) or not isinstance(variant.get("cases"), list):
            raise NativeEvidenceError("missing native consumer case results")
        variant_id = variant.get("id")
        if not isinstance(variant_id, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", variant_id):
            raise NativeEvidenceError("invalid native compiler variant name")
        for case in variant["cases"]:
            if not isinstance(case, dict) or not isinstance(case.get("execution"), dict):
                raise NativeEvidenceError("missing native case execution")
            case_id = case.get("case")
            if not isinstance(case_id, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", case_id):
                raise NativeEvidenceError("invalid native case id")
            log_file = (root / "logs" / variant_id / ("case-" + case_id + ".stderr.txt")).resolve()
            if not log_file.is_relative_to(root) or not log_file.is_file():
                raise NativeEvidenceError("original native tool stderr log missing")
            data = log_file.read_bytes()
            if hashlib.sha256(data).hexdigest() != case["execution"].get("stderr_sha256"):
                raise NativeEvidenceError("original native tool stderr SHA-256 does not match report")
            stderr = data.decode("utf-8", "replace")
            if kind == "clippy":
                argv = case["execution"].get("argv")
                strict = isinstance(argv, list) and argv[2:3] == ["--require-lint"]
                code = _registered_lint(argv[:2] + argv[3:] if strict else argv)
                available = _available(stderr, code) if strict else None
                if available is False:
                    if (case.get("unsupported") != [code + ".present", code + ".count"]
                            or case.get("status") != "coverage_gap"
                            or stderr.partition("\n")[2].strip()):
                        raise NativeEvidenceError("incorrect unavailable lint evidence")
                    sites, expected = set(), {}
                else:
                    if case.get("unsupported"):
                        raise NativeEvidenceError("unexpected unsupported keys")
                    sites = _sites(stderr, code)
                    expected = _decisions(code, sites)
                findings.append({
                    "variant": variant_id, "case": case_id, "lint": code, "registered": available,
                    "sites": [dict(package=p, file=f, line=line, column=col)
                              for p, f, line, col in sorted(sites)],
                })
            else:
                expected = extract_kani_native(stderr, case_id)
            if json.dumps(case.get("observed"), sort_keys=True) != json.dumps(expected, sort_keys=True):
                raise NativeEvidenceError(f"{variant_id}/{case_id}: adapter result differs from real native evidence")
            verified += 1
    if not verified:
        raise NativeEvidenceError("no native records")
    return {
        **({"clippy_findings": findings} if kind == "clippy" else {}),
        "native_verified": True,
        "consumer": kind,
        "native_case_records": verified,
        "interpretation": "Reparsed original native tool stderr; not new tool execution or compiler soundness proof",
    }


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: python3 integrations/native_audit.py clippy|kani REPORT_DIR")
    try:
        print(json.dumps(native_replay(sys.argv[1], Path(sys.argv[2])),
                         sort_keys=True, indent=2))
    except (OSError, ValueError, KeyError) as exc:
        print(f"NATIVE_AUDIT_REJECTED {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
