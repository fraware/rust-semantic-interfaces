"""Translate real stock Kani+CBMC proof verdicts to compatibility-kit decisions.

A real deliberately false proof is a valid observation with verdict FAILED.
It is *not* translated to a process failure. Compiler errors, skipped
harnesses, missing property checks and crashes are never accepted as verdicts.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

if __package__:
    from .build import KANI, build_env, text
else:
    from build import KANI, build_env, text

CASES = {
    "same_trait_foo": ("tests/kani/Stubbing/stub_trait_method.rs",
                       "83f4f74cbb13282c4353ba4413275dce918f98f2",
                       "check_stub_trait_a_foo", ("-Z", "stubbing")),
    "same_trait_bar": ("tests/kani/Stubbing/stub_trait_method.rs",
                       "83f4f74cbb13282c4353ba4413275dce918f98f2",
                       "check_stub_trait_a_bar", ("-Z", "stubbing")),
    "other_trait_bar": ("tests/kani/Stubbing/stub_trait_method.rs",
                        "83f4f74cbb13282c4353ba4413275dce918f98f2",
                        "check_stub_trait_b_bar", ("-Z", "stubbing")),
    "supertrait": ("tests/kani/Stubbing/stub_trait_supertrait.rs",
                    "3793e0adc18fc1ffee50ed43df95f1e7b4c7aceb",
                    "check_stub_supertrait_method", ("-Z", "stubbing")),
    "method_generics": ("tests/kani/Stubbing/stub_generic_trait_function.rs",
                        "1a817f3d8c0eb66a4f0b314ce8e739d70bacc69f",
                        "harness", ("-Z", "stubbing")),
    "trait_contract": ("tests/kani/FunctionContracts/generic_trait_method.rs",
                        "7d5bc32215481d0247e236ef79de4da978aea991",
                        "generic_contract", ("-Z", "function-contracts", "-Z", "stubbing")),
    "wrong_assertion": ("tests/kani/Stubbing/stub_trait_method.rs",
                        "83f4f74cbb13282c4353ba4413275dce918f98f2",
                        "check_stub_trait_a_foo", ("-Z", "stubbing")),
}
HARNESS = re.compile(r"^\s*Checking harness\s+(.+?)\.\.\.\s*$", re.MULTILINE)
VERDICT = re.compile(r"\bVERIFICATION\s*:\s*-\s*(SUCCESSFUL|FAILED)\b")
STATUS = re.compile(r"\bStatus\s*:\s*(SUCCESS|FAILURE)\b")
CHECK = re.compile(r"^\s*Check\s+\d+\s*:", re.MULTILINE)
ANSI = re.compile(r"\x1b\[[0-9;]*m")
FATAL = ("internal compiler error", "thread 'rustc' panicked", "TIMEOUT:")


def extract_verdict(output: str, exit_code: int, harness: str) -> tuple[str, bool]:
    """Parse native Kani output independently of the kit's JSON oracle."""
    clean = ANSI.sub("", output)
    if any(token in clean for token in FATAL):
        raise ValueError("compiler crash or timeout in verifier evidence")
    matches = HARNESS.findall(clean)
    if len(matches) != 1 or matches[0].split("::")[-1] != harness:
        raise ValueError(f"wrong selected Kani harness: {matches}")
    finals = VERDICT.findall(clean)
    if len(finals) != 1 or not CHECK.search(clean):
        raise ValueError(f"missing unique verifier verdict or property check: {finals}")
    statuses = STATUS.findall(clean)
    if not statuses:
        raise ValueError("no individual property status in verifier output")
    result = finals[0]
    if result == "SUCCESSFUL":
        if exit_code != 0 or "FAILURE" in statuses:
            raise ValueError("success verdict conflicts with process or failed property")
    else:
        if exit_code == 0 or "FAILURE" not in statuses:
            raise ValueError("failed verdict has no failed property or nonzero exit")
    return result, "FAILURE" in statuses


def selected_fixture(target: Path, label: str, folder: Path) -> tuple[Path, str]:
    """Require the original upstream file's Git blob before adding any mutation."""
    source_path, blob, _, _ = CASES[label]
    source = target / source_path
    if text(["git", "-C", str(target), "hash-object", str(source)]) != blob:
        raise ValueError(f"Kani upstream regression source drift for {label}")
    if label != "wrong_assertion":
        return source, blob
    original = source.read_text(encoding="utf-8")
    before = "assert_eq!(x.foo(), 1);"
    after = "assert_eq!(x.foo(), 999);"
    if original.count(before) != 1:
        raise ValueError("negative-control exact anchor missing or duplicated")
    modified = original.replace(before, after, 1)
    output = folder / "deliberately_false_assertion.rs"
    output.write_text(modified, encoding="utf-8")
    return output, hashlib.sha256(output.read_bytes()).hexdigest()


def main(argv: list[str]) -> int:
    if len(argv) != 1 or argv[0] not in CASES:
        print("usage: python3 probe.py CASE_ID", file=sys.stderr)
        return 2
    label = argv[0]
    tc = os.environ.get("RUSTUP_TOOLCHAIN")
    if tc not in KANI:
        print(f"unapproved compiler channel {tc}", file=sys.stderr)
        return 3
    target = Path(__file__).resolve().parent / "_work" / tc
    expected_sha = KANI[tc][0]
    if not (target / "scripts/kani").is_file() or text(
        ["git", "-C", str(target), "rev-parse", "HEAD"]
    ) != expected_sha:
        print("stock Kani checkout missing or not pinned", file=sys.stderr)
        return 3
    source_path, _, harness, flags = CASES[label]
    with tempfile.TemporaryDirectory(prefix="rust-compat-kani-fixture-") as work:
        source, fixture_sha = selected_fixture(target, label, Path(work))
        command = [
            str(target / "scripts/kani"), str(source),
            "--harness", harness, "--exact", *flags, "--output-format=regular",
        ]
        env = build_env()
        env["PATH"] = str(target / "scripts") + os.pathsep + env.get("PATH", "")
        try:
            proc = subprocess.run(
                command, cwd=target, env=env, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, text=True, errors="replace",
                timeout=210, check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            print(f"KANI_PROBE_EXECUTION_ERROR {exc}", file=sys.stderr)
            return 3
    print("KANI_NATIVE_COMMAND " + repr(command), file=sys.stderr)
    print(f"KANI_SOURCE_BLOB {fixture_sha}", file=sys.stderr)
    print("KANI_NATIVE_EXIT " + str(proc.returncode), file=sys.stderr)
    print("KANI_NATIVE_OUTPUT_BEGIN", file=sys.stderr)
    print(proc.stdout, file=sys.stderr)
    try:
        verdict, failed = extract_verdict(proc.stdout, proc.returncode, harness)
    except ValueError as exc:
        print(f"KANI_INVALID_VERIFICATION_EVIDENCE {exc}", file=sys.stderr)
        return 3
    import json
    print(json.dumps({
        "schema_version": 1,
        "decisions": {
            "kani.verification": verdict,
            "kani.failed_property_present": failed,
        },
        "unsupported": [],
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main(sys.argv[1:]))
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"KANI_CONSUMER_PROBE_ERROR {exc}", file=sys.stderr)
        raise SystemExit(3) from exc
