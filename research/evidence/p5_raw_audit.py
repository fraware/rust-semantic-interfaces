"""Independent offline audit of original P5 causal-exposure ZIP bytes.

This checker does not import the P5 source transformer, runner, or acceptance
parser. It reopens the original archived artifact, cross-checks the CI manifest,
reparses each original Kani/CBMC log and each deliberately injected fault, and
compares original compiler binary digests with reported artifacts.

A passing result supports observed reachability and fault sensitivity only.
It is not proof of compiler soundness or third-party review.
"""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
import re
import sys
import zipfile

from trait_e2e_audit import select, verify_log

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = 17315087146
ZIP_SHA256 = "b6fc8ccbce1d2545c50a0f0e44c4fb156049a0685529dab0a5200abe64a0348a"
KANI_COMMIT = "9bf41c80c4f6aa222b437f0bcf80d15c632b2867"
RUSTC_COMMIT = "137d1d49458b73b7b85d2c1599d8730886d65e47"

# The task names were frozen in P5 before execution. Counts were observed
# afterward and are checked here for original-record fidelity, not prediction.
PROBES = (
    ("same_trait_foo", "check_stub_trait_a_foo", "83f4f74cbb13282c4353ba4413275dce918f98f2", 7),
    ("same_trait_bar", "check_stub_trait_a_bar", "83f4f74cbb13282c4353ba4413275dce918f98f2", 7),
    ("other_trait_bar", "check_stub_trait_b_bar", "83f4f74cbb13282c4353ba4413275dce918f98f2", 7),
    ("supertrait", "check_stub_supertrait_method", "3793e0adc18fc1ffee50ed43df95f1e7b4c7aceb", 5),
    ("subtrait", "check_stub_subtrait_method", "3793e0adc18fc1ffee50ed43df95f1e7b4c7aceb", 5),
    ("method_generics", "harness", "1a817f3d8c0eb66a4f0b314ce8e739d70bacc69f", 6),
)
FAULTS = ("same_trait_bar", "other_trait_bar")
MODES = {
    "probe": ("1a5be9bccd8dcfb72c885ecc969d142b94264f59",
              "31be4e2e0d314b2e17c196fad986677227d5520d8ae296ad53a6604f12c01950"),
    "fault_stable": ("8596ef519386b0182d37566ffe15d07c7b818f78",
                     "5daf52329989f8b26b02c6cc55cc20968981e12e7d96ca5c6f1ec027e1691035"),
    "fault_legacy": ("5ca83be233a350b65cf928a8d199a3a7a8e5faa2",
                     "b5bce190679e9e0d778df4aa2e2895077db5adf8d3acd2cab08d85e137a8e72f"),
}
SIGNATURES = {
    "fault_stable": "P5_POISON_STABLE_BAR",
    "fault_legacy": "P5_POISON_LEGACY_BAR",
}
MARKER = re.compile(r"P5_CALL\s+(stable|legacy)\s+([A-Za-z_][A-Za-z0-9_]*)")


def calls(text: str) -> list[tuple[str, str]]:
    """Extract runtime call markers independently from original raw stderr."""
    return MARKER.findall(text)


def read_mode(z: zipfile.ZipFile, mode: str) -> dict:
    """Verify one fixed original experiment arm and every selected input."""
    if mode not in MODES:
        raise ValueError(f"unregistered arm: {mode}")
    blob, compiler_sha = MODES[mode]
    first = select(z, f"{mode}/transform.tsv").decode("utf-8").strip().split("\t")
    if first != ["P5_VARIANT", mode, blob]:
        raise ValueError(f"{mode}: wrong modified source Git blob")
    patch = select(z, f"{mode}/source.patch").decode("utf-8", "replace")
    if "kani-compiler/src/kani_middle/resolve.rs" not in patch:
        raise ValueError(f"{mode}: wrong source path in patch")
    wanted = ("P5_CALL",) if mode == "probe" else (SIGNATURES[mode],)
    if any(v not in patch for v in wanted):
        raise ValueError(f"{mode}: incorrect recorded source edit")
    for unwanted in (v for name, v in SIGNATURES.items() if name != mode):
        if unwanted in patch:
            raise ValueError(f"{mode}: mixed experimental fault variants")

    report = json.loads(select(z, f"{mode}/results.json"))
    if report.get("mode") != mode or report.get("kani_commit") != KANI_COMMIT:
        raise ValueError(f"{mode}: incorrect source revision or arm")
    if report.get("compiler_binary_sha256") != compiler_sha:
        raise ValueError(f"{mode}: unknown built compiler executable")
    compiled = select(z, f"{mode}/compiled.txt").decode("utf-8").split()
    if not compiled or compiled[0] != compiler_sha:
        raise ValueError(f"{mode}: original binary hash record differs")

    selected = PROBES if mode == "probe" else tuple(
        p for p in PROBES if p[0] in FAULTS
    )
    rows = report.get("cases")
    if not isinstance(rows, list) or len(rows) != len(selected):
        raise ValueError(f"{mode}: incorrect number of selected tasks")
    if [v.get("label") for v in rows] != [p[0] for p in selected]:
        raise ValueError(f"{mode}: wrong task order or identity")

    totals = {"stable": 0, "legacy": 0}
    for row, (label, harness, original_blob, observed_count) in zip(
        rows, selected, strict=True
    ):
        if row.get("harness") != harness or row.get("source_blob") != original_blob:
            raise ValueError(f"{mode}/{label}: source input or harness drift")
        command = row.get("args")
        if not isinstance(command, list):
            raise ValueError("missing actual Kani command")
        try:
            index = command.index("--harness")
        except ValueError as exc:
            raise ValueError(f"{mode}/{label}: no proof harness selector") from exc
        if index + 1 >= len(command) or command[index + 1] != harness or "--exact" not in command:
            raise ValueError(f"{mode}/{label}: non-exact harness selection")
        raw = select(z, f"{mode}/{label}.log")
        text = raw.decode("utf-8", errors="replace")
        if hashlib.sha256(raw).hexdigest() != row.get("log_sha256"):
            raise ValueError(f"{mode}/{label}: raw log checksum discrepancy")
        if mode == "probe":
            verify_log(text, harness, True, row["exit"])
            events = calls(text)
            for site in ("stable", "legacy"):
                n = sum(key == site for key, _ in events)
                if n != observed_count:
                    raise ValueError(
                        f"{mode}/{label}: recorded {site} call count {n}, expected {observed_count}"
                    )
                totals[site] += n
            expected_trace = [
                line.strip() for line in text.splitlines()
                if "P5_CALL" in line and ("stable" in line or "legacy" in line)
            ]
            if expected_trace != row.get("trace"):
                raise ValueError(f"{mode}/{label}: trace extraction disagrees with raw log")
            if row.get("poisons") or row.get("proof") != "SUCCESSFUL":
                raise ValueError(f"{mode}/{label}: invalid selected positive proof")
        else:
            needle = SIGNATURES[mode]
            if needle not in text or row.get("exit") == 0 or row.get("exit") == 124:
                raise ValueError(f"{mode}/{label}: targeted helper fault not reached")
            if row.get("poisons") != [needle] or row.get("proof") is not None:
                raise ValueError(f"{mode}/{label}: false fault classification")
            if calls(text):
                raise ValueError(f"{mode}/{label}: unexpected probe markers in fault build")
    return {
        "mode": mode,
        "cases": len(rows),
        "original_compiler_sha256": compiler_sha,
        "runtime_calls": totals,
        "expected_faults": 0 if mode == "probe" else len(rows),
    }


def audit_original(data: bytes, expected_digest: str) -> dict:
    """Verify immutable archive and parse real Kani and CBMC outputs."""
    got = hashlib.sha256(data).hexdigest()
    if got != expected_digest:
        raise ValueError(f"wrong original ZIP SHA-256: {got}")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if z.testzip() is not None:
            raise ValueError("invalid ZIP CRC")
        rust = select(z, "compiler.txt").decode("utf-8")
        if f"commit-hash: {RUSTC_COMMIT}" not in rust.splitlines():
            raise ValueError("incorrect Rust compiler")
        cbmc = select(z, "cbmc-version.txt").decode("utf-8")
        if not re.search(r"\b6\.11\.0\b", cbmc):
            raise ValueError("incorrect CBMC backend")
        results = [read_mode(z, mode) for mode in MODES]
    if sum(r["runtime_calls"]["stable"] for r in results) != 37:
        raise ValueError("independent stable call total mismatch")
    if sum(r["runtime_calls"]["legacy"] for r in results) != 37:
        raise ValueError("independent legacy call total mismatch")
    if sum(r["expected_faults"] for r in results) != 4:
        raise ValueError("wrong number of fault-sensitive cases")
    return {
        "archive_sha256": got,
        "modes": results,
        "successful_positive_proofs": 6,
        "trace_calls_per_site": 37,
        "distinct_fault_sensitive_runs": 4,
        "independent_read_only_replay": True,
        "scope": "selected real Kani paths, not all language programs",
    }


def main() -> None:
    manifest = json.loads((ROOT / "evidence/manifest.json").read_text())
    matches = [
        a for entry in manifest["runs"] for a in entry.get("artifacts", [])
        if a["id"] == ARTIFACT_ID and a.get("state") == "archived"
    ]
    if len(matches) != 1 or matches[0].get("sha256") != ZIP_SHA256:
        raise ValueError("P5 artifact not uniquely preserved by archive manifest")
    original_zip = ROOT / "evidence" / matches[0]["path"]
    result = audit_original(original_zip.read_bytes(), ZIP_SHA256)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
