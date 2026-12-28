"""Independent evaluator for frozen P18. No product code imports."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import time
import zipfile

OUT = Path("p18-evidence").resolve()
CLI = "rust-semantic-compat"
PIN = "+1.90.0"
COUNTER = """#[derive(Copy)]
struct Item<'a>(&'a std::cell::Cell<u64>);
impl Clone for Item<'_> {
    fn clone(&self) -> Self {
        self.0.set(self.0.get()+1);
        *self
    }
}
"""


def require(ok, message):
    if not ok:
        raise ValueError(message)


def measure(root, case):
    log = OUT / case["id"]
    log.mkdir()
    rows = []

    def run(stage, label, *args, allowed=(0,)):
        start = time.perf_counter()
        proc = subprocess.run(args, cwd=root, capture_output=True, timeout=90)
        rows.append(dict(stage=stage, label=label, args=list(map(str, args)),
                         rc=proc.returncode, seconds=time.perf_counter()-start))
        (log / "commands.json").write_text(json.dumps(rows, indent=2))
        (log / (label + ".out")).write_bytes(proc.stdout)
        (log / (label + ".err")).write_bytes(proc.stderr)
        require(proc.returncode in allowed, label + ": " + proc.stderr.decode()[-300:])
        return proc.stdout.decode(), proc.returncode

    def source(key):
        prefix = COUNTER if case["id"] == "counted_copy" else ""
        return (prefix + "pub fn sample(x:u64, y:u64)->i128 {\n    " +
                case["body"].replace("EDIT", case[key]) + "\n}\n")

    root.joinpath("src").mkdir()
    src = root / "src/lib.rs"
    src.write_text(source("before"))
    (root / "Cargo.toml").write_text('[package]\nname="subject"\nversion="0.1.0"\nedition="2021"\n')
    run("setup", "lock", "cargo", PIN, "generate-lockfile", "--offline")
    flags = ["--offline", "--locked", "--lib"]
    run("native", "diagnostic", "cargo", PIN, "clippy", *flags, "--message-format=json")
    run("native", "fix", "cargo", PIN, "clippy", *flags, "--fix", "--allow-no-vcs", "--allow-dirty")
    (log / "actual.rs").write_bytes(src.read_bytes())
    original, edited = source("before"), src.read_text()
    # Clippy sometimes consumes the surrounding pair of parentheses in the span.
    # Require exact replacement of that span and execute the actual edited bytes.
    allowed_sources = {source("after")}
    if "(EDIT)" in case["body"]:
        allowed_sources.add(original.replace("(" + case["before"] + ")", case["after"], 1))
    require(edited in allowed_sources, "different automatic edit")
    for key, code in (("original", original), ("edited", edited)):
        (log / (key + ".rs")).write_text(code)
        (root / "ordinary.rs").write_text(code + "fn main(){ assert!(" + case["normal"] + "); }\n")
        run("native", key + "-compile", "rustc", PIN, "--edition=2021", "-C", "overflow-checks=yes",
            "ordinary.rs", "-o", "ordinary")
        run("native", key + "-ordinary", "./ordinary")

    report = log / "review"
    _, rc = run("scan", "review", CLI, "review-edits", log / "diagnostic.out",
                "--out", report, allowed=(0, 1, 2))
    data = json.loads((report / "review.json").read_text())
    findings = data["findings"]
    require(data["build_success"] and rc != 2, "incomplete scan")
    require(len(findings) == 1, "expected exactly one modeled site")
    item, = findings
    require(item["original"] in (case["before"], "(" + case["before"] + ")")
            and item["suggested"] == case["after"]
            and original.replace(item["original"], item["suggested"], 1) == edited,
            "diagnostic differs from registered replacement")
    site = item["id"]
    alerted = item["status"] == "review"
    require(rc == int(alerted), "scan exit drift")
    if alerted:
        driver = (report / (site + ".rs")).read_text()
        for key, code in (("a", original), ("b", edited)):
            (root / "driver.rs").write_text(code + driver)
            run("probe", key + "-compile", "rustc", PIN, "--edition=2021", "-C", "overflow-checks=yes",
                "driver.rs", "-o", key)
        streams = []
        for i, key in enumerate("abba"):
            label = "run-" + str(i)
            run("probe", label, "./" + key)
            streams.append(log / (label + ".out"))
        out, status = run("probe", "comparison", CLI, "compare-edits", report / "review.json",
                          site, *streams, allowed=(0, 1))
        changes = json.loads(out)["changes"]
        observed = [[str(x) for x in c["input"] + [c["original"], c["edited"]]] for c in changes]
        require(status == int(bool(observed)), "comparison exit drift")
    else:
        observed = []
    expected = [[str(x) for x in c] for c in case["expected"]]
    return dict(alerted=alerted, changed=bool(observed), correct=observed == expected,
                risk=item["risk"], observed=observed)


def replay():
    """Only reopen previously collected JSON. Three invocations per full checkout."""
    for path in sorted(Path("evidence/p17").glob("repeat-*.zip")):
        log = OUT / path.stem
        log.mkdir()
        with zipfile.ZipFile(path) as archive:
            stream = archive.read("diagnosis-1.90.0.out")
        (log / "stream").write_bytes(stream)
        calls = []
        for n in range(3):
            start = time.perf_counter()
            result = subprocess.run([CLI, "review-edits", log / "stream", "--out", log / str(n)],
                                    capture_output=True, timeout=30)
            calls.append(dict(seconds=time.perf_counter()-start, rc=result.returncode))
            data = json.loads(result.stdout)
            require(data["cargo_sha256"] == hashlib.sha256(stream).hexdigest(), "input drift")
            require((log / "0/review.json").read_bytes() == (log / str(n) / "review.json").read_bytes(),
                    "nondeterministic review")
        (log / "cost.json").write_text(json.dumps(calls))


if __name__ == "__main__":
    OUT.mkdir()
    replay()
    results = []
    for case in json.loads(Path(__file__).with_name("cases.json").read_text()):
        row = dict(id=case["id"], label=case["label"])
        try:
            with tempfile.TemporaryDirectory() as tmp:
                row.update(measure(Path(tmp), case))
        except (ValueError, KeyError, OSError, subprocess.TimeoutExpired) as exc:
            row["unresolved"] = str(exc)
        commands = OUT / case["id"] / "commands.json"
        if commands.exists():
            costs = json.loads(commands.read_text())
            row["seconds"] = {s: sum(c["seconds"] for c in costs if c["stage"] == s)
                              for s in ("setup", "native", "scan", "probe")}
        print("P18", json.dumps(row), flush=True)
        results.append(row)
        (OUT / "results.json").write_text(json.dumps(results, indent=2))
    require(len(results) == 11, "missing slots")
