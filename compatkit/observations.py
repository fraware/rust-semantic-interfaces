"""Offline triage of Cargo JSON and paired observations. Never execute input."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re

RULES = {
    "manual_is_multiple_of": ("zero_divisor", "Check whether a zero divisor reaches this operation.",
                              [(0, 0), (1, 0), (4, 2), (5, 2)]),
    "manual_div_ceil": ("overflow", "Check the largest representable numerator and overflow policy.",
                        [(0, 1), (5, 2), (2**64 - 2, 2), (2**64 - 1, 2)]),
    "clone_on_copy": ("clone_effect", "Observe a clone counter or another relevant side effect.",
                      [(1, 0), (2, 0)]),
    "manual_dangling_ptr": ("address", "Compare numeric addresses or resource IDs. Never dereference.",
                            [(0, 0)]),
}


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def classify(name, original, prefix=""):
    """Identify narrow single-line controls. Never infer facts across arbitrary statements."""
    expr = original.strip()
    if expr.startswith("(") and expr.endswith(")"):
        expr = expr[1:-1].strip()
    uint = r"u(?:8|16|32|64|128|size)"
    ident = r"[A-Za-z_][A-Za-z0-9_]*"
    number = r"([0-9][0-9_]*)(?:" + uint + r")?"
    if name == "manual_is_multiple_of":
        literal = re.fullmatch(r"[^%\n]+%\s*" + number + r"\s*(?:==|!=)\s*0", expr)
        if literal and int(literal[1].replace("_", "")) > 0:
            return "literal_control"
        match = re.fullmatch(ident + r"\s*%\s*(" + ident + r")\s*(?:==|!=)\s*0", expr)
        if match:
            divisor = match[1]
            # Require a primitive binding and an adjacent guard in the same expression.
            binding = rf"let\s+{divisor}\s*=\s*{ident}\s+as\s+{uint}\s*;\s*"
            guard = rf"(?:{divisor}\s*==\s*0\s*\|\||{divisor}\s*!=\s*0\s*&&)\s*"
            simple = rf"(?:let\s+{ident}\s*=\s*{ident}\s+as\s+{uint}\s*;\s*)?"
            if re.fullmatch(r"\s*" + simple + binding + r"(?:if\s+|\(\s*)" + guard, prefix):
                return "guard_control"
            declaration = rf"\s*const\s+{divisor}\s*:\s*{uint}\s*=\s*" + number + r"\s*;\s*"
            constant = re.fullmatch(declaration + simple + rf"(?:if\s+|\(\s*)?(?:{ident}\s*!=\s*0\s*&&\s*)?",
                                    prefix)
            if constant and int(constant[1].replace("_", "")) > 0:
                return "constant_control"
    if name == "clone_on_copy":
        clone = re.fullmatch(r"(" + ident + r")\.clone\(\)", expr)
        if clone and re.fullmatch(rf"\s*let\s+{clone[1]}\s*:\s*{uint}\s*=\s*{number}\s*;\s*"
                                  rf"let\s+{ident}\s*=\s*", prefix):
            return "primitive_control"
    return RULES[name][0]


def finding(event, name):
    msg = event["message"]
    sites = [s for s in msg["spans"] if s["is_primary"]]
    require(len(sites) == 1, "ambiguous primary site")
    site = sites[0]
    row = dict(package=event["package_id"], file=site["file_name"], line=site["line_start"],
               column=site["column_start"], lint=name, status="unsupported")
    groups = [[s for s in c["spans"] if s.get("suggested_replacement") is not None]
              for c in msg["children"]]
    groups = [g for g in groups if g]
    if len(groups) != 1 or len(groups[0]) != 1:
        return row
    span = groups[0][0]
    if (span.get("suggestion_applicability") != "MachineApplicable" or span.get("expansion")
            or site.get("expansion") or len(span["text"]) != 1
            or span["line_start"] != span["line_end"] or span["file_name"] != site["file_name"]
            or not site["byte_start"] <= span["byte_start"] < span["byte_end"] <= site["byte_end"]):
        return row
    line = span["text"][0]["text"]
    start, end = span["column_start"] - 1, span["column_end"] - 1
    require(0 <= start < end <= len(line), "invalid source extent")
    original = line[start:end]
    require(len(original.encode()) == span["byte_end"] - span["byte_start"], "span width mismatch")
    risk = classify(name, original, line[:start])
    row.update(status="control" if risk.endswith("_control") else "review",
               risk=risk, original=original, suggested=span["suggested_replacement"])
    if row["status"] == "review":
        row.update(question=RULES[name][1], inputs=RULES[name][2])
    return row


def probe(row):
    """Generate only constant data and an opaque site ID. The caller supplies sample."""
    pairs = ", ".join(f"({a}u64, {b}u64)" for a, b in row["inputs"])
    return '''// Implement fn sample(x: u64, y: u64) -> i128 in the enclosing file.
// Cast x to the actual input width. Expose side effects or addresses as integers.
fn main() {
    for (x, y) in [''' + pairs + '''] {
        let value = std::panic::catch_unwind(|| sample(x, y));
        let result = value.map_or_else(|_| "panic".to_string(), |v| v.to_string());
        println!("''' + row["id"] + ''' {x} {y} {result}");
    }
}
'''


def scan(path, out):
    """Require a complete stream. Keep denied diagnostics and propagate build failure."""
    sha = hashlib.sha256()
    finished = None
    rows = {}
    ignored = set()
    with path.open("rb") as stream:
        for raw in stream:
            sha.update(raw)
            event = json.loads(raw)
            require(isinstance(event, dict) and finished is None, "invalid or trailing Cargo event")
            reason = event["reason"]
            if reason == "build-finished":
                finished = event["success"]
                require(type(finished) is bool, "invalid build status")
            elif reason == "compiler-message":
                code = (event["message"]["code"] or {}).get("code") or ""
                if not code.startswith("clippy::"):
                    continue
                name = code[8:]
                if name not in RULES:
                    ignored.add(code)
                    continue
                row = finding(event, name)
                key = tuple(row[k] for k in ("package", "file", "line", "column", "lint"))
                require(rows.setdefault(key, row) == row, "conflicting site evidence")
            else:
                require(reason in ("compiler-artifact", "build-script-executed"), "unknown Cargo event")
    require(finished is not None, "incomplete Cargo stream")
    out.mkdir(parents=True)
    for row in rows.values():
        row["id"] = digest(json.dumps(row, sort_keys=True).encode())
        if row["status"] == "review":
            (out / (row["id"] + ".rs")).write_text(probe(row))
    report = dict(cargo_sha256=sha.hexdigest(), build_success=finished, unmodeled=sorted(ignored),
                  findings=list(rows.values()))
    (out / "review.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))
    if not finished or any(r["status"] == "unsupported" for r in rows.values()):
        return 2
    return int(any(r["status"] == "review" for r in rows.values()))


def compare(report, site, paths):
    """Use complete ordered ABBA streams, bound to the same diagnostic."""
    data = json.loads(report.read_bytes())
    rows = [r for r in data["findings"] if r["id"] == site and r["status"] == "review"]
    require(len(rows) == 1 and len(paths) == 4, "expected one site and four observations")
    row = rows[0].copy()
    row.pop("id")
    require(digest(json.dumps(row, sort_keys=True).encode()) == site, "site drift")
    inputs = row["inputs"]
    require(inputs == [list(pair) for pair in RULES[row["lint"]][2]], "input drift")
    outcomes = []
    for path in paths:
        lines = path.read_text().splitlines()
        require(len(lines) == len(inputs), "incomplete observation")
        values = []
        for line, (x, y) in zip(lines, inputs):
            parts = line.split()
            require(len(parts) == 4 and parts[:3] == [site, str(x), str(y)]
                    and re.fullmatch(r"panic|-?(0|[1-9][0-9]*)", parts[3]), "invalid observation")
            values.append(parts[3])
        outcomes.append(values)
    a, b, c, d = outcomes
    require(a == d and b == c, "unstable observations")
    changes = [dict(input=i, original=u, edited=v) for i, u, v in zip(inputs, a, b) if u != v]
    print(json.dumps(dict(site=site, changes=changes, build_success=data["build_success"])))
    return int(bool(changes)) if data["build_success"] else 2
