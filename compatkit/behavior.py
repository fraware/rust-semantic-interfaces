"""Matched tests for trusted standalone Cargo packages using standard libtest output."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import tomllib

from .runner import _execute


def parse_tests(data, status):
    """Require complete libtest summaries and account for every executed name."""
    lines = data.decode().splitlines()
    tests = []
    summaries = 0
    active = None
    for line in lines:
        start = re.fullmatch(r"running (\d+) tests?", line)
        item = re.fullmatch(r"test (.+) \.\.\. (ok|FAILED|ignored)(?:, .*)?", line)
        end = re.fullmatch(r"test result: (ok|FAILED)\. (\d+) passed; (\d+) failed; "
                           r"(\d+) ignored; 0 measured; 0 filtered out;.*", line)
        if start:
            if active is not None:
                raise ValueError("nested test output")
            active, size = [], int(start[1])
        elif item:
            if active is None:
                raise ValueError("unexpected test result")
            active.append((item[1], item[2]))
        elif end:
            if active is None or len(active) != size:
                raise ValueError("missing test results")
            counts = [sum(v == state for _, v in active) for state in ("ok", "FAILED", "ignored")]
            if counts != list(map(int, end.groups()[1:])) or (end[1] == "FAILED") != bool(counts[1]):
                raise ValueError("test count mismatch")
            tests.extend(active)
            summaries += 1
            active = None
    failed = sorted(k for k, v in tests if v == "FAILED")
    names = sorted(k for k, v in tests if v != "ignored")
    if (active is not None or not summaries or len(set(names)) != len(names)
            or status != (101 if failed else 0)):
        raise ValueError("incomplete or ambiguous test run")
    return {"names": names, "failed": failed}


def matched(run, original, suggested, version, workspace):
    """Use one source path, separate clean target directories, and an ABBA order."""
    from .diagnose import inventory, require
    observations = []
    work = workspace / "matched"
    for label, src in (("original-1", original), ("suggested-1", suggested),
                       ("suggested-2", suggested), ("original-2", original)):
        shutil.copytree(src, work)
        name = "behavior-" + label
        data, status = run(name, version, work, "cargo", "test", "--offline", "--locked",
                           "--all-targets", "--no-fail-fast", "--target-dir",
                           str(workspace / name), "--", "--test-threads=1")
        require(inventory(work) == inventory(src), "test changed source")
        observations.append(parse_tests(data, status))
        shutil.rmtree(work)
    a, b, c, d = observations
    require(a == d and b == c, "inconsistent test repetitions")
    require(a["names"] == b["names"] and not a["failed"], "changed test inventory or failing baseline")
    verdict = "no_tests" if not a["names"] else "regression" if b["failed"] else "tests_passed"
    return dict(status=verdict, version=version, **b)


def check_fix(manifest, pin, lint, out):
    """Apply a selected lint in a temporary crate, then test the actual source delta."""
    from .diagnose import inventory, require
    require(re.fullmatch(r"[1-9]\d*\.\d+\.\d+", pin), "use a numeric release")
    require(re.fullmatch(r"clippy::[a-z][a-z0-9_]*", lint), "expected clippy::lint_name")
    manifest = manifest.resolve(strict=True)
    root = manifest.parent
    out = out.resolve()
    require(manifest.name == "Cargo.toml" and not out.is_relative_to(root), "use external output")
    pkg = tomllib.loads(manifest.read_text())
    require("package" in pkg and "workspace" not in pkg and "workspace" not in pkg["package"]
            and not any((p / "Cargo.toml").exists() for p in root.parents), "standalone package only")
    files = inventory(root)
    require("Cargo.lock" in files and not any(k.endswith("/Cargo.toml") for k in files),
            "expected one locked package")
    out.mkdir(parents=True)
    report = dict(status="incomplete", lint=lint, version=pin, inputs=files, commands={})

    def save():
        (out / "behavior.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")

    def run(label, version, cwd, *args):
        env = dict(os.environ, RUSTUP_TOOLCHAIN=version, CARGO_TERM_COLOR="never")
        result = _execute(args, cwd=cwd, env=env, output=out / "logs" / pin / label, timeout=180)
        report["commands"][label] = result
        save()
        require(not result["timed_out"] and not result["spawn_error"] and
                result["stdout_bytes"] <= 64 * 1024 * 1024, label + " execution failure")
        return (out / result["stdout"]).read_bytes(), result["exit_code"]

    with tempfile.TemporaryDirectory(prefix="compat-fix-") as tmp:
        base = Path(tmp)
        a, b = base / "original", base / "edited"
        for key in files:
            (a / key).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(root / key, a / key)
        require(inventory(a) == files, "copy drift")
        shutil.copytree(a, b)
        identity, rc = run("identity", pin, a, "rustc", "-vV")
        require(rc == 0 and "release: " + pin in identity.decode().splitlines(), "wrong release")
        sha, = re.findall(r"(?m)^commit-hash: ([0-9a-f]{40})$", identity.decode())
        report["commit"] = sha
        flags = ("--", "-A", "clippy::all", "-W", lint)
        data, rc = run("baseline", pin, a, "cargo", "clippy", "--locked", "--offline",
                       "--all-targets", "--message-format=json", "--target-dir", str(base / "target"), *flags)
        require(rc == 0 and inventory(a) == files, "baseline failed")
        sites = set()
        candidates = set()
        for line in data.splitlines():
            msg = json.loads(line).get("message") or {}
            if (msg.get("code") or {}).get("code") == lint:
                for child in msg["children"]:
                    edits = [s for s in child["spans"] if s.get("suggested_replacement") is not None]
                    if any(s.get("suggestion_applicability") != "MachineApplicable" for s in edits):
                        continue
                    group = tuple(sorted((s["file_name"], s["byte_start"], s["byte_end"],
                                          s["suggested_replacement"]) for s in child["spans"]
                                         if s.get("suggested_replacement") is not None
                                         and s.get("suggestion_applicability") == "MachineApplicable"))
                    if group:
                        candidates.add(group)
                sites.update((s["file_name"], s["line_start"], s["column_start"])
                             for s in msg["spans"] if s["is_primary"])
        require(len(sites) == 1, "expected one selected warning site")
        report["site"] = site = sites.pop()
        _, rc = run("fix", pin, b, "cargo", "clippy", "--fix", "--allow-no-vcs", "--allow-dirty",
                    "--locked", "--offline", "--all-targets", "--target-dir", str(base / "fixed"), *flags)
        after = inventory(b)
        require(rc == 0 and after.keys() == files.keys(), "fix failed or modified file inventory")
        delta = [k for k in files if files[k] != after[k]]
        require(delta == [site[0]] and delta[0].endswith(".rs"), "missing or ambiguous source delta")
        require(len(candidates) == 1, "expected one automatic suggestion")
        source = (a / site[0]).read_bytes()
        limit = len(source)
        for file, start, end, text in reversed(candidates.pop()):
            require(file == site[0] and 0 <= start <= end <= limit, "unsupported spans")
            source = source[:start] + text.encode() + source[end:]
            limit = start
        require(source == (b / site[0]).read_bytes(), "automatic fix included unrelated changes")
        report["edited_sha256"] = after[site[0]]
        shutil.copyfile(b / site[0], out / "edited.rs")
        from .diagnose import parse_cargo
        for label, src in (("original", a), ("edited", b)):
            data, rc = run("check-" + label, pin, src, "cargo", "check", "--all-targets",
                           "--offline", "--locked", "--message-format=json",
                           "--target-dir", str(base / ("check-" + label)))
            errors = parse_cargo(data, rc)
            require(inventory(src) == (files if label == "original" else after), "check changed source")
            if errors:
                require(label == "edited", "original fails Cargo check")
                report.update(status="compile_regression",
                              errors=[(e.get("code") or {}).get("code") for e in errors])
                save()
                print(json.dumps({"status": report["status"], "errors": report["errors"]}))
                return 1
        report["compiled"] = True
        save()
        result = matched(run, a, b, pin, base)
        require(inventory(root) == files, "checkout drift")
        report.update(result)
        save()
        print(json.dumps(result, sort_keys=True))
        return {"tests_passed": 0, "regression": 1, "no_tests": 2}[result["status"]]
