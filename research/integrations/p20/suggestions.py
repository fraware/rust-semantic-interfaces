"""Measure diagnostic proposals and a prepared native qualification on the six positives."""
from pathlib import Path
import json
import subprocess
import tempfile
import time
from zipfile import ZipFile

OUT = Path("native-results").resolve()


def need(test, msg):
    if not test:
        raise ValueError(msg)


def apply(source, spans):
    data = source.encode()
    limit = len(data)
    for s in sorted(spans, key=lambda span: span["byte_start"], reverse=True):
        a, b = s["byte_start"], s["byte_end"]
        need(s["file_name"] == "probe.rs" and 0 <= a <= b <= limit, "invalid span")
        data = data[:a] + s["suggested_replacement"].encode() + data[b:]
        limit = a
    return data.decode()


def measure(case, log, root, kind, source):
    rows = []
    def run(label, *args):
        start = time.perf_counter()
        p = subprocess.run(args, cwd=root, capture_output=True, timeout=60)
        rows.append(dict(label=label, args=args, rc=p.returncode, seconds=time.perf_counter()-start))
        (log / (label + ".out")).write_bytes(p.stdout)
        (log / (label + ".err")).write_bytes(p.stderr)
        return p
    values = {}
    (log / (kind + ".rs")).write_text(source)
    (root / "probe.rs").write_text(source)
    for side in ("before", "after"):
        name = kind + "-" + side
        p = run(name, "rustc", "+" + case[side], "--edition=2021", "--error-format=json", "probe.rs")
        values[side] = dict(compiled=p.returncode == 0)
        if p.returncode == 0:
            app = run(name + "-run", "./probe")
            values[side].update(marker=app.stderr == b"TRAIT\n", agrees=app.returncode == 0 and
                                app.stdout == (case["expect"] + "\n").encode())
    (log / (kind + ".json")).write_text(json.dumps(rows, indent=2))
    return dict(outcomes=values, seconds=sum(c["seconds"] for c in rows))


if __name__ == "__main__":
    OUT.mkdir()
    results = {}
    cases = json.loads(Path(__file__).with_name("cases.json").read_text())
    with ZipFile("evidence/p20/probes-17519035823.zip") as z:
        for case in cases:
            if not case["qualification"]:
                continue
            key = case["id"]
            log = OUT / key
            log.mkdir()
            rows = results[key] = {}
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                original = case["src"]
                body = original.split("fn observe", 1)[1].split("{", 1)[1].split("}", 1)[0].strip()
                explicit = original.replace(body, case["qualification"], 1)
                rows["prepared"] = measure(case, log, root, "prepared", explicit)
                for side in ("before", "after"):
                    events = z.read(key + "/native-" + side + ".err").splitlines()
                    for event in map(json.loads, events):
                        for child in event["children"]:
                            edits = [s for s in child["spans"] if s.get("suggested_replacement") is not None]
                            if edits:
                                kind = side + "-" + edits[0]["suggestion_applicability"]
                                need(kind not in rows, "multiple alternatives")
                                rows[kind] = measure(case, log, root, kind, apply(original, edits))
            print("P20", key, list(rows), flush=True)
            (OUT / "results.json").write_text(json.dumps(results, indent=2))
