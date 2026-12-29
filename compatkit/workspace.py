"""Generate and execute a locked, offline Cargo workspace compatibility check."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inventory(root: Path) -> dict[str, str]:
    """Bind all ordinary workspace files, including untracked build inputs."""
    def fail(error):
        raise error

    files = {}
    for folder, dirs, names in os.walk(root, onerror=fail):
        base = Path(folder)
        if base == root:
            dirs[:] = [d for d in dirs if d not in (".git", "target")]
        for name in dirs + names:
            path = base / name
            if path.is_symlink() or (name in names and not path.is_file()):
                raise ValueError(f"unsupported workspace input {path}")
        for name in names:
            if name == ".git":
                continue
            path = base / name
            files[path.relative_to(root).as_posix()] = digest(path)
    return files


def prepare(manifest: Path, before: str, after: str, lint: str | None, out: Path) -> Path:
    root = manifest.resolve(strict=True).parent
    if manifest.name != "Cargo.toml" or not (root / "Cargo.lock").is_file():
        raise ValueError("use the workspace root Cargo.toml with an existing Cargo.lock")
    if out.resolve().is_relative_to(root):
        raise ValueError("choose a fresh output directory outside the workspace")
    if before == after:
        raise ValueError("choose distinct toolchain labels")
    if lint and not re.fullmatch(r"clippy::[a-z][a-z0-9_]*", lint):
        raise ValueError("expected a named clippy::lint")
    catalog = inventory(root)
    out.mkdir(parents=True, exist_ok=False)
    (out / "inventory.json").write_text(json.dumps(catalog, sort_keys=True))
    shutil.copyfile(__file__, out / "workspace.py")
    cases = []
    for mode in (["check", "clippy"] if lint else ["check"]):
        cases.append({
            "id": mode, "argv": ["python3", "-I", "workspace.py", str(root), mode]
            + ([lint] if mode == "clippy" else []),
            "expected": {"decisions": {"accepted": True, "diagnostics": []}},
        })
    plan = {"schema_version": 1, "project": "cargo-workspace", "timeout_seconds": 600,
            "variants": [{"id": "before", "toolchain": before},
                         {"id": "after", "toolchain": after}],
            "inputs": [{"path": f, "sha256": digest(out / f)}
                       for f in ("workspace.py", "inventory.json")], "cases": cases}
    target = out / "check.json"
    target.write_text(json.dumps(plan, indent=2) + "\n")
    return target


def decide(events: list, status: int, members: dict, lint: str | None) -> dict:
    """Require a complete Cargo stream. Keep member, target and location per finding."""
    if status not in (0, 101) or not events or not members:
        raise ValueError("missing workspace or Cargo output")
    finals = [e for e in events if e["reason"] == "build-finished"]
    if len(finals) != 1 or finals[0] is not events[-1] or finals[0]["success"] is not (status == 0):
        raise ValueError("inconsistent Cargo completion")
    artifacts = set()
    findings = set()
    errors = 0
    for event in events:
        package = event.get("package_id")
        if event["reason"] == "compiler-artifact" and "custom-build" not in event["target"]["kind"]:
            artifacts.add(package)
        if event["reason"] != "compiler-message":
            continue
        msg = event["message"]
        code = (msg.get("code") or {}).get("code")
        if code in ("unknown_lints", "renamed_and_removed_lints"):
            raise ValueError("unknown or obsolete lint")
        if msg["level"] == "error":
            if not code or package not in members:
                raise ValueError("unclassified build or dependency failure")
            errors += 1
        elif not lint or code != lint or package not in members:
            continue
        for span in [s for s in msg["spans"] if s["is_primary"]] or [None]:
            if span is None:
                raise ValueError("diagnostic lacks a source location")
            findings.add((members[package], event["target"]["name"], code,
                          span["file_name"], span["line_start"], span["column_start"]))
    if bool(status) != bool(errors) or (not status and set(members) - artifacts):
        raise ValueError("incomplete member coverage or unexplained Cargo failure")
    return {"accepted": not status, "diagnostics": [list(x) for x in sorted(findings)]}


def require_lint(listing: str, lint: str) -> None:
    """Only accept individual enabled-driver lint entries, excluding group summaries."""
    for line in listing.splitlines():
        fields = line.split()
        if (len(fields) >= 2 and fields[0].replace("-", "_") == lint
                and fields[1] in {"allow", "warn", "deny", "forbid"}):
            return
    raise ValueError(f"{lint} unavailable in clippy-driver -W help")


def execute(root: Path, mode: str, lint: str | None = None) -> dict:
    catalog = json.loads(Path("inventory.json").read_text())
    if inventory(root) != catalog:
        raise ValueError("workspace changed before execution")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "source"
        for name in catalog:
            target = work / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(root / name, target)
        if inventory(work) != catalog:
            raise ValueError("copy differs from inventory")
        env = dict(os.environ, CARGO_TARGET_DIR=str(Path(tmp) / "build"), CARGO_NET_OFFLINE="true")
        def cargo(*args):
            return subprocess.run(["cargo", *args], cwd=work, env=env, stdout=subprocess.PIPE)

        meta = cargo("metadata", "--format-version=1", "--no-deps", "--locked", "--offline")
        meta.check_returncode()
        data = json.loads(meta.stdout)
        if Path(data["workspace_root"]).resolve() != work.resolve():
            raise ValueError("expected root workspace manifest")
        members = {p["id"]: p["name"] for p in data["packages"] if p["id"] in data["workspace_members"]}
        if set(members) != set(data["workspace_members"]):
            raise ValueError("incomplete workspace metadata")
        print("workspace members:", sorted(members.values()), file=sys.stderr)
        args = [mode, "--locked", "--offline", "--workspace", "--all-targets", "--message-format=json"]
        if lint:
            version = cargo("clippy", "--version")
            version.check_returncode()
            print(version.stdout.decode().strip(), file=sys.stderr)
            listing = subprocess.check_output(
                ["rustup", "run", env["RUSTUP_TOOLCHAIN"], "clippy-driver", "-W", "help"],
                cwd=work, env=env, text=True)
            require_lint(listing, lint)
            args.extend(["--no-deps", "--", "--force-warn", lint])
        result = cargo(*args)
        sys.stderr.buffer.write(result.stdout)
        if inventory(work) != catalog or inventory(root) != catalog:
            raise ValueError("workspace changed during execution")
        return decide([json.loads(line) for line in result.stdout.splitlines()],
                      result.returncode, members, lint)


if __name__ == "__main__":
    try:
        answer = execute(Path(sys.argv[1]), *sys.argv[2:])
        print(json.dumps({"schema_version": 1, "decisions": answer, "unsupported": []}))
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError) as exc:
        sys.exit(f"workspace observation unavailable: {exc}")
