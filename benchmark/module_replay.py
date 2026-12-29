"""Compile one pinned upstream module in isolation and inspect a Clippy suggestion."""
import hashlib
import json
from pathlib import Path
import tempfile
import tomllib
from urllib.request import urlopen

from effects import run
from natural import single_edit
from sites import SITES, check_site

SITE, = [s for s in SITES if s["context"] == "concrete"]
BASE = "https://raw.githubusercontent.com/holaplex/hub-cli/babcbf955020e200af6c03f8a9766f06d8eed427/"
LOCK = "a219848cf5b5fff56eab99eff58fbcb01e328ffe8efb0215c9021ae8eb20c3c1"


def fetch(path, digest):
    with urlopen(BASE + path, timeout=45) as response:
        raw = response.read(200_000)
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"unexpected {path}")
    return raw


def pins(lock):
    return {(r["name"], r["version"], r["source"], r["checksum"])
            for r in tomllib.loads(lock.decode())["package"] if "source" in r}


def replay(root, version, original, lock):
    cargo = ["cargo", "+" + version]
    (root / "src").mkdir()
    path = root / "src/lib.rs"
    path.write_bytes(original)
    (root / "Cargo.toml").write_text(
        '[package]\nname="module_probe"\nversion="0.1.0"\nedition="2021"\n'
        '[dependencies]\ndispose="=0.5.0"\nparking_lot="=0.12.1"\n')
    graph = root / "Cargo.lock"
    graph.write_bytes(lock)
    fetch_result = run(root, *cargo, "fetch")
    if fetch_result.returncode:
        raise RuntimeError(fetch_result.stderr[-900:])
    resolved = pins(graph.read_bytes())
    if not resolved or not resolved <= pins(lock):
        raise RuntimeError(f"unregistered dependencies: {resolved - pins(lock)}")

    def command(action, *args):
        return run(root, *cargo, action, "--locked", "--offline", "--lib", *args)

    def messages(proc):
        events = [json.loads(line) for line in proc.stdout.splitlines()]
        if not any(e["reason"] == "build-finished" for e in events):
            raise RuntimeError(proc.stderr[-900:])
        return [e["message"] for e in events if e["reason"] == "compiler-message"]

    check = command("check")
    if check.returncode:
        raise RuntimeError(check.stderr[-900:])
    lint = command("clippy", "--message-format=json")
    lint.check_returncode()
    hits = [m for m in messages(lint) if (m.get("code") or {}).get("code") == "clippy::manual_repeat_n"]
    row = dict(version=version, dependencies=len(resolved), sites=len(hits))
    if not hits:
        return row
    edit = single_edit(hits, original)
    if edit is None:
        raise ValueError("ambiguous edit")
    changed, applicability = edit
    site, = [s for s in hits[0]["spans"] if s["is_primary"]]
    if site["line_start"] != SITE["line"]:
        raise ValueError("wrong site")
    path.write_bytes(changed)
    edited = command("check", "--message-format=json")
    errors = [m for m in messages(edited) if m["level"] == "error" and m["spans"]]
    codes = sorted({(m["code"] or {}).get("code") for m in errors})
    if bool(edited.returncode) != bool(errors):
        raise ValueError("incomplete compilation")
    path.write_bytes(original)
    fixed = command("clippy", "--fix", "--allow-no-vcs")
    after = path.read_bytes()
    state = "unchanged" if after == original else "applied" if after == changed else "other"
    return dict(row, applicability=applicability, errors=codes,
                fixed=state, fix_exit=fixed.returncode, final_check=command("check").returncode,
                edited_sha256=hashlib.sha256(changed).hexdigest())


if __name__ == "__main__":
    src = fetch("src/common/toposort.rs", SITE["sha256"])
    check_site(SITE, src.decode())
    lock = fetch("Cargo.lock", LOCK)
    rows = []
    for version in ("1.85.0", "1.86.0", "1.101.0"):
        with tempfile.TemporaryDirectory() as work:
            rows.append(replay(Path(work), version, src, lock))
            print("MODULE", json.dumps(rows[-1]), flush=True)
    if rows != json.loads(Path(__file__).with_name("module-baseline.json").read_text()):
        raise RuntimeError("pinned downstream outcomes changed")
