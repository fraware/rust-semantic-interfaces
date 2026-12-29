"""Measure natural Clippy changes against builds, tests and actual edit compilation."""
import json
from pathlib import Path
import subprocess
import tempfile
from outcomes import verify

from consumer import SOURCE
from lints import CASES

# Original unedited probe + a deterministic exercise of the implicated API.
CONTROLS = {
    10870: ("1.70.0", 'assert_eq!(merge(Label("A"),None),"AA");'),
    13578: ("1.83.0", "impl Ref for &u32{} fn accepts<T:Ref>(){} accepts::<Box<u32>>();"),
    13900: ("1.75.0", 'assert_eq!(pair(String::from("a")),"a/a");'),
    14013: ("1.86.0", "assert_eq!(*access(&std::sync::Arc::new(9)),9);"),
    14091: ("1.86.0", "let mut values=vec![]; assert_eq!(Guard(6,&mut values).id(),6);"),
    14833: ("1.81.0", "f();"),
    15176: ("1.88.0", "let handler=|_:u16| {}; receive(Box::new(&handler));"),
}


def single_edit(messages, data):
    """Retain a single unambiguous replacement group and its original applicability."""
    if len(messages) != 1:
        return None
    groups = []
    for child in messages[0]["children"]:
        spans = [s for s in child["spans"] if s.get("suggested_replacement") is not None]
        if spans:
            groups.append(spans)
    if len(groups) != 1:
        return None
    limit = len(data)
    for s in sorted(groups[0], key=lambda x: x["byte_start"], reverse=True):
        a, b = s["byte_start"], s["byte_end"]
        if s["file_name"] != "src/lib.rs" or not 0 <= a <= b <= limit:
            return None
        data = data[:a] + s["suggested_replacement"].encode() + data[b:]
        limit = a
    return data, sorted({s["suggestion_applicability"] for s in groups[0]})


def trial(issue, version, test, root):
    name, source = ("redundant_clone", SOURCE) if issue == 10870 else CASES[issue]
    lint = "clippy::" + name
    (root / "Cargo.toml").write_text('[package]\nname="probe"\nversion="0.1.0"\nedition="2021"\n')
    path = root / "src/lib.rs"
    path.parent.mkdir()
    path.write_text(source + "\n#[test] fn exercise() {" + test + "}\n")
    cargo = ["cargo", "+" + version]
    subprocess.run(cargo + ["generate-lockfile", "--offline"], check=True, cwd=root)
    def run(action, *args):
        return subprocess.run(cargo + [action, "--locked", "--offline", "--message-format=json", *args],
                              cwd=root, text=True, capture_output=True, timeout=90)
    def messages(proc):
        events = [json.loads(line) for line in proc.stdout.splitlines() if line.startswith("{")]
        if not any(e["reason"] == "build-finished" for e in events):
            raise RuntimeError(proc.stderr)
        return [e["message"] for e in events if e["reason"] == "compiler-message"]
    def findings(proc):
        proc.check_returncode()
        return [m for m in messages(proc) if (m.get("code") or {}).get("code") == lint]
    run("check", "--all-targets").check_returncode()
    original = run("test", "--lib")
    original.check_returncode()
    if "exercise ... ok" not in original.stdout:
        raise RuntimeError(original.stdout)
    default = findings(run("clippy", "--lib"))
    forced = findings(run("clippy", "--lib", "--", "--force-warn", lint))
    record = dict(issue=issue, version=version, build=True, test=True, default=len(default), forced=len(forced))
    edit = single_edit(forced, path.read_bytes())
    if edit:
        data, applicability = edit
        record["applicability"] = applicability
        path.write_bytes(data)
        edited = run("check", "--all-targets", "--target-dir", "fresh")
        codes = sorted({(m.get("code") or {}).get("code") or m["message"][:100]
                        for m in messages(edited) if m["level"] == "error" and m.get("spans")})
        if bool(codes) != bool(edited.returncode):
            raise RuntimeError("unclassified edit outcome")
        record["edit_errors"] = codes
        if not codes:
            result = run("test", "--lib", "--target-dir", "fresh")
            if not any("exercise ... " + outcome in result.stdout for outcome in ("ok", "FAILED")):
                raise RuntimeError("incomplete test result")
            record["edit_test"] = result.returncode == 0
    return record


if __name__ == "__main__":
    observations = []
    for issue, (version, test) in CONTROLS.items():
        with tempfile.TemporaryDirectory() as work:
            observations.append(trial(issue, version, test, Path(work)))
            print("NATURAL", json.dumps(observations[-1]), flush=True)
    verify("NATURAL", observations)
