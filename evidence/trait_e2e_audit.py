"""Independent, read-only replay of archived real Kani+CBMC P2 and P4 outcomes.

This verifier does not import the private experiment's result checker, test
runner, or source metadata module. It reads original content-addressed ZIP
bytes, independently reparses tool output, and checks session provenance.
It establishes archived observation fidelity, not compiler soundness.
"""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
CASES = (
    ("same_trait_foo", "check_stub_trait_a_foo", "83f4f74cbb13282c4353ba4413275dce918f98f2"),
    ("same_trait_bar", "check_stub_trait_a_bar", "83f4f74cbb13282c4353ba4413275dce918f98f2"),
    ("other_trait_bar", "check_stub_trait_b_bar", "83f4f74cbb13282c4353ba4413275dce918f98f2"),
    ("supertrait", "check_stub_supertrait_method", "3793e0adc18fc1ffee50ed43df95f1e7b4c7aceb"),
    ("subtrait", "check_stub_subtrait_method", "3793e0adc18fc1ffee50ed43df95f1e7b4c7aceb"),
    ("method_generics", "harness", "1a817f3d8c0eb66a4f0b314ce8e739d70bacc69f"),
    ("trait_contract", "generic_contract", "7d5bc32215481d0247e236ef79de4da978aea991"),
    ("default_contract_unqualified", "unqualified_default_contract", "7d5bc32215481d0247e236ef79de4da978aea991"),
    ("default_contract_qualified", "qualified_default_contract", "7d5bc32215481d0247e236ef79de4da978aea991"),
    ("generic_verified_stub", "verified_generic_stub", "7d5bc32215481d0247e236ef79de4da978aea991"),
)
FAIL_LABEL = "negative_stub_assertion"
EXPECTED = (
    ("P2", 17312113904, "7ff2c6697d81d942f1bccf2abd795737eff3c15e68dddd034848d15580092dcb",
     "9bf41c80c4f6aa222b437f0bcf80d15c632b2867",
     "137d1d49458b73b7b85d2c1599d8730886d65e47"),
    ("P4", 17312975975, "5481c0ee8a6e3bad6f96a37ca5ef9865a83cb835e87ea95eecb3afde1b4ab6b0",
     "e5998cb6b4294dc57ae6c0f9fa95474832b7c632",
     "78147363537551730187a46a130ed2bc2b08a8bd"),
)
HARNESS_RE = re.compile(r"^\s*Checking harness ([^\n]+?)\.\.\.\s*$", re.MULTILINE)
VERDICT_RE = re.compile(r"\bVERIFICATION\s*:\s*-\s*(SUCCESSFUL|FAILED)\b")
STATUS_RE = re.compile(r"\bStatus\s*:\s*(SUCCESS|FAILURE)\b")
CHECK_RE = re.compile(r"^\s*Check\s+[0-9]+\s*:", re.MULTILINE)
COLOR_RE = re.compile(r"\x1b\[[0-9;]*m")


def select(z: zipfile.ZipFile, suffix: str) -> bytes:
    """Pick exactly one ZIP member by a complete relative path suffix."""
    matches = [
        n for n in z.namelist()
        if n == suffix or n.endswith("/" + suffix)
    ]
    if len(matches) != 1:
        raise ValueError(f"{suffix}: expected unique ZIP member, found {matches}")
    member = z.getinfo(matches[0])
    if member.file_size > 12_000_000 or member.is_dir():
        raise ValueError(f"{suffix}: invalid content type or size")
    return z.read(matches[0])


def verify_log(text: str, harness: str, expect_success: bool, exit_code: int) -> None:
    """Reparse original verifier output without calling any P2/P4 check code."""
    clean = COLOR_RE.sub("", text)
    if "TIMEOUT:" in clean or "internal compiler error" in clean.lower():
        raise ValueError("timeout or compiler crash in claimed verification")
    found = HARNESS_RE.findall(clean)
    if len(found) != 1 or found[0].split("::")[-1] != harness:
        raise ValueError(f"selected harness mismatch: {harness}: {found}")
    verdicts = VERDICT_RE.findall(clean)
    if len(verdicts) != 1:
        raise ValueError("missing or duplicate final verifier verdict")
    if len(CHECK_RE.findall(clean)) == 0:
        raise ValueError("zero checked properties")
    statuses = STATUS_RE.findall(clean)
    if not statuses:
        raise ValueError("no per-property verification status")
    if expect_success:
        if exit_code != 0 or verdicts[0] != "SUCCESSFUL" or "FAILURE" in statuses:
            raise ValueError(f"positive harness not verified: {harness}")
    else:
        if exit_code == 0 or verdicts[0] != "FAILED" or "FAILURE" not in statuses:
            raise ValueError("deliberately wrong assertion was not rejected")


def audit_zip(
    data: bytes, *,
    experiment: str,
    expected_sha: str,
    kani_commit: str,
    rust_commit: str,
) -> dict:
    """Validate original ZIP bytes and every frozen case in both compiler arms."""
    observed = hashlib.sha256(data).hexdigest()
    if observed != expected_sha:
        raise ValueError(f"{experiment}: artifact checksum changed")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if z.testzip() is not None:
            raise ValueError("ZIP CRC check failed")
        version = select(z, "rustc-version.txt").decode("utf-8")
        if f"commit-hash: {rust_commit}" not in version.splitlines():
            raise ValueError("wrong pinned rustc")
        cbmc = select(z, "cbmc-version.txt").decode("utf-8")
        if not re.search(r"\b6\.11\.0\b", cbmc):
            raise ValueError("incorrect CBMC toolchain")
        compiled = []
        negative_hashes = []
        for arm in ("original", "public"):
            root = f"{arm}/"
            summary = json.loads(select(z, root + "results.json"))
            if summary.get("kani_commit") != kani_commit or summary.get("arm") != arm:
                raise ValueError("wrong upstream Kani revision or arm")
            binary_hash = summary.get("compiler_binary_sha256", "")
            if not re.fullmatch(r"[a-f0-9]{64}", binary_hash):
                raise ValueError("unusable compiler digest")
            compiled.append(binary_hash)
            cases = summary.get("cases", [])
            if len(cases) != len(CASES) + 1:
                raise ValueError("incomplete or duplicated task count")
            dictionary = {r["case"]: r for r in cases}
            if len(dictionary) != len(cases):
                raise ValueError("duplicate task identities")
            if set(dictionary) != {v[0] for v in CASES} | {FAIL_LABEL}:
                raise ValueError("task selection drift")
            negative = select(z, root + "negative_fixture.rs")
            if negative.count(b"assert_eq!(x.foo(), 999);") != 1:
                raise ValueError("control does not contain registered false assertion")
            negative_hash = hashlib.sha256(negative).hexdigest()
            negative_hashes.append(negative_hash)
            for label, harness, blob in (*CASES, (FAIL_LABEL, "check_stub_trait_a_foo", negative_hash)):
                row = dictionary[label]
                expected_ok = label != FAIL_LABEL
                if row.get("harness") != harness or row.get("expected_success") != expected_ok:
                    raise ValueError(f"wrong task in {arm}/{label}")
                if row.get("source_hash") != blob:
                    raise ValueError(f"wrong input source SHA in {arm}/{label}")
                command = row.get("command", [])
                if not isinstance(command, list):
                    raise ValueError("missing original CLI invocation")
                # The proof harness must be uniquely selected; simple substring
                # filtering caused an actual earlier false acceptance.
                try:
                    i = command.index("--harness")
                except ValueError as exc:
                    raise ValueError("missing harness selection") from exc
                if i + 1 >= len(command) or command[i + 1] != harness or "--exact" not in command:
                    raise ValueError(f"non-exact harness selection: {label}")
                log_bytes = select(z, root + label + ".log")
                log = log_bytes.decode("utf-8", "replace")
                if hashlib.sha256(log_bytes).hexdigest() != row.get("log_sha256"):
                    raise ValueError(f"{arm}/{label}: original log SHA mismatch")
                verify_log(log, harness, expected_ok, row.get("exit_code"))
        if compiled[0] == compiled[1]:
            raise ValueError("source arms used identical compiler bytes")
        if negative_hashes[0] != negative_hashes[1]:
            raise ValueError("negative-control mutation differs across arms")
    return {
        "experiment": experiment,
        "archive_sha256": observed,
        "kani_commit": kani_commit,
        "rustc_commit": rust_commit,
        "positive_checks": 2 * len(CASES),
        "expected_failed_controls": 2,
        "total_harness_observations": 2 * (len(CASES) + 1),
        "compilers_distinct": True,
    }


def main() -> None:
    manifest = json.loads((ROOT / "evidence/manifest.json").read_text())
    registered = {
        a["id"]: a for run in manifest["runs"] for a in run.get("artifacts", [])
        if a["state"] == "archived"
    }
    output = []
    for label, artifact_id, checksum, kani_sha, rust_sha in EXPECTED:
        a = registered.get(artifact_id)
        if a is None or a["sha256"] != checksum:
            raise ValueError(f"{label}: archived manifest identity or checksum mismatch")
        if Path(a["path"]).name != f"github-actions-artifact-{artifact_id}.zip":
            raise ValueError("unexpected archive path")
        data = (ROOT / "evidence" / a["path"]).read_bytes()
        output.append(audit_zip(
            data, experiment=label, expected_sha=checksum,
            kani_commit=kani_sha, rust_commit=rust_sha,
        ))
    result = {
        "independent_replayed_archives": len(output),
        "harness_observations": sum(r["total_harness_observations"] for r in output),
        "expected_failures": sum(r["expected_failed_controls"] for r in output),
        "audits": output,
        "interpretation": "independent raw ZIP log replay; not proof soundness",
    }
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
