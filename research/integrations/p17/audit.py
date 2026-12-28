"""Grade P17 archives independently of the installed package, using only stdlib."""
from pathlib import Path
import collections
import hashlib
import json
import re
import sys
import tempfile
import zipfile


def inventory(text):
    """Count complete standard libtest executions. Ignore unrelated benchmark output."""
    names = []
    summaries = 0
    active = None
    for line in text.splitlines():
        if match := re.fullmatch(r"running (\d+) tests?", line):
            if active is not None:
                return None
            active, size = [], int(match[1])
        elif match := re.fullmatch(r"test (.+) \.\.\. (ok|FAILED|ignored)(?:, .*)?", line):
            if active is None:
                return None
            active.append(match.groups())
        elif line.startswith("test result: "):
            match = re.match(r"test result: ok\. (\d+) passed; 0 failed; (\d+) ignored; 0 measured; 0 filtered out;", line)
            if not match or active is None or len(active) != size:
                return None
            counts = collections.Counter(v for _, v in active)
            if [counts["ok"], counts["ignored"]] != list(map(int, match.groups())):
                return None
            names.extend(k for k, v in active if v == "ok")
            summaries += 1
            active = None
    return sorted(names) if summaries and active is None else None


def audit(root):
    manifest = root / "SHA256SUMS"
    for line in manifest.read_text().splitlines() if manifest.exists() else []:
        digest, path = line.split("  ", 1)
        if hashlib.sha256((root / path).read_bytes()).hexdigest() != digest:
            raise ValueError(f"stream drift in {path}")
    data = json.loads((root / "run.json").read_text())
    commands = {c["name"]: c for c in data["commands"]}

    def ok(name):
        return commands.get(name, {}).get("rc") == 0

    def read(name):
        p = root / (name + ".out")
        return p.read_text(errors="replace") if p.exists() else ""

    if "side" in data:
        if not ok("clean") or not ok("boundary"):
            raise ValueError("unverified historical probe")
        observations = re.findall(r"P17 row=(\d+) interval=(\d+) result=(None|Some\(\w+\))", read("boundary"))
        if len(observations) != 4:
            raise ValueError("incomplete boundary output")
        suite = inventory(read("suite"))
        return dict(repository=data["case"]["repo"], revision=data["case"][data["side"]],
                    suite_rc=commands["suite"]["rc"], tests=len(suite) if suite else None,
                    suite_seconds=commands["suite"]["seconds"], observations=observations,
                    observed_seconds=round(data["wall_seconds"], 3))
    if not manifest.is_file():
        raise ValueError("missing stream manifest")
    times = {arm: sum(c["seconds"] for c in commands.values() if c["arm"] == arm)
             for arm in ("shared", "native", "kit", "probe", "grade", "floor")}
    times["native"] += data.get("copy_seconds", 0)
    times["kit"] += data.get("review_seconds", 0)
    issues = []
    old, new = data.get("1.89.0"), data.get("1.90.0")
    if not ok("diagnosis-1.89.0") or "unknown lint: `clippy::manual_is_multiple_of`" not in read("diagnosis-1.89.0"):
        issues.append("unconfirmed old lint absence")
    if old != [] or not new:
        issues.append("transition")
    if not ok("historical") or not ok("actual") or not read("historical") or read("historical") != read("actual"):
        issues.append("edit")
    if not ok("validation") or data.get("remaining") != []:
        issues.append("lint")
    a, b = [inventory(read(n)) for n in ("original", "edited")]
    if not (ok("original") and ok("edited") and a and a == b):
        issues.append("tests")
    kit = root / "kit/behavior.json"
    detail = json.loads(kit.read_text()) if kit.exists() else {}
    agreement = (not issues and ok("candidate") and ok("kit-diff") and
                 read("kit-diff") == read("actual") and ok("kit-validation") and
                 data.get("kit_remaining") == [] and detail.get("status") == "tests_passed"
                 and detail.get("names") == a and detail.get("failed") == [])
    if agreement:
        for label in ("original-1", "original-2", "suggested-1", "suggested-2"):
            cmd = detail["commands"]["behavior-" + label]
            path = root / "kit" / cmd["stdout"]
            if cmd["exit_code"] or inventory(path.read_text()) != a:
                raise ValueError(f"unconfirmed kit outcome on {label}")
    for pin in ("1.86.0", "1.87.0"):
        key = pin + "-edited"
        if key in commands and ok(pin + "-original") and not ok(key):
            diagnostics = [json.loads(line).get("message") or {} for line in read(key).splitlines()]
            errors = [m for m in diagnostics if m.get("level") == "error"]
            if errors and all((m.get("code") or {}).get("code") == "E0658"
                              and "unsigned_is_multiple_of" in m["message"] for m in errors):
                data["api_failure"] = pin
    return dict(api_failure=data.get("api_failure"), repository=data["case"]["repo"], sites=[len(x) if x is not None else None for x in (old, new)],
                tests=[len(x) if x is not None else None for x in (a, b)],
                native="pass" if not issues else "unresolved", issues=issues,
                kit="pass" if agreement else "unresolved", reported=detail.get("status"),
                floor_checks={n: c["rc"] for n, c in commands.items() if n.startswith(("1.86.", "1.87."))},
                failures=[n for n in commands if not ok(n)],
                seconds={k: round(v, 3) for k, v in times.items()},
                charged={k: round(times["shared"] + times[k], 3) for k in ("native", "kit")})


if __name__ == "__main__":
    for directory in sys.argv[1:]:
        path = Path(directory)
        if path.is_dir():
            result = audit(path)
        else:
            with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(path) as archive:
                archive.extractall(tmp)
                result = audit(Path(tmp))
        print(json.dumps(result, sort_keys=True))
