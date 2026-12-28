"""Experimental method-selection checks on trusted single-file Rust probes."""
from __future__ import annotations

import difflib
import json
import os
from pathlib import Path
import re
import tempfile

from .runner import _execute, _sha

IDENT = r"[A-Za-z_][A-Za-z_0-9]*"
PATH = rf"{IDENT}(?:::{IDENT})*"
ARG = rf"&?(?:{IDENT}|[0-9][0-9_]*(?:[iu](?:8|16|32|64|128|size))?)"
CALL = re.compile(
    rf"(?m)^[ \t]*(?:pub )?fn observe\([^\n()]*\)[^{{}}\n]*\{{[ \t]*"
    rf"(?P<call>(?P<receiver>{IDENT})\.(?P<method>{IDENT})\("
    rf"(?P<args>(?:{ARG}(?:, *{ARG})*)?)\))[ \t]*\}}[ \t]*$"
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def selected(mir, method):
    """Match one emitted call in observe. Ignore definitions and other functions."""
    bodies = re.findall(r"(?ms)^fn observe\([^\n]*\{(.*?)^\}", mir)
    require(len(bodies) == 1, "expected one MIR body for observe")
    targets = re.findall(r"(?m)^\s*_\d+ = ([^()\n;]+)::" + re.escape(method)
                         + r"\([^\n]*\) -> ", bodies[0])
    require(len(targets) == 1, "missing or ambiguous MIR call")
    target = targets[0]
    require(re.fullmatch(r"[a-zA-Z0-9_:<> ]+", target), "unsupported MIR receiver")
    return target + "::" + method


def replacements(source, match, trait):
    """Consider by-value and shared-borrow forms in increasing textual length."""
    start, end = match.span("call")
    args = match["args"]
    for borrow in ("", "&"):
        text = f"{trait}::{match['method']}({borrow}{match['receiver']}"
        yield source[:start] + text + (", " + args if args else "") + ")" + source[end:]


def local_error(diagnostics, source, match):
    start, end = [len(source[:index].encode()) for index in match.span("call")]
    errors = [d for d in diagnostics if d["level"] == "error" and d.get("spans")]
    return bool(errors) and all(
        (d.get("code") or {}).get("code") in ("E0308", "E0061", "E0277", "E0599")
        and any(s["is_primary"] and s["file_name"] == "probe.rs"
                and start <= s["byte_start"] < s["byte_end"] <= end for s in d["spans"])
        for d in errors)


def resolve(path, before, after, trait, expected, out):
    """Compare two pinned releases and emit a patch only after dual validation."""
    require(before != after and all(re.fullmatch(r"1\.\d+\.\d+", v) for v in (before, after)),
            "expected two distinct Rust release pins")
    require(re.fullmatch(PATH, trait), "expected an in-scope trait path")
    path = path.resolve(strict=True)
    require(re.fullmatch(r"[A-Za-z0-9_-]+\.rs", path.name), "simple .rs filename required")
    source = path.read_bytes().decode()
    require(source.endswith("\n") and "\r" not in source, "expected LF source with final newline")
    matches = list(CALL.finditer(source))
    require(len(matches) == 1, "expected one simple observe method call")
    site = matches[0]
    method = site["method"]
    out = out.resolve()
    out.mkdir(parents=True)
    report = dict(status="incomplete", source_sha256=_sha(path), before=before, after=after,
                  trait=trait, method=method, expected=expected, commands={}, results={})

    def save():
        (out / "resolution.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")

    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)

        def run(pin, step, *args):
            record = _execute(args, cwd=work, env=dict(os.environ, RUSTUP_TOOLCHAIN=pin),
                              output=out / "logs" / pin / step, timeout=60)
            report["commands"][pin + "/" + step] = record
            save()
            require(not record["spawn_error"] and not record["timed_out"] and
                    max(record["stdout_bytes"], record["stderr_bytes"]) <= 16 * 1024**2,
                    "incomplete command " + step)
            return record["exit_code"], (out / record["stdout"]).read_bytes(), out / record["stderr"]

        def observe(pin, label, text):
            (work / "probe.rs").write_text(text)
            base = out / "logs" / pin
            (base / (label + ".rs")).write_text(text)
            code, _, err = run(pin, label, "rustc", "--edition=2021", "--error-format=json",
                               "--emit=mir,link", "probe.rs")
            diagnostics = [json.loads(line) for line in err.read_text().splitlines()]
            result = dict(compiled=code == 0, codes=[d["code"]["code"] for d in diagnostics if d.get("code")])
            report["results"][pin + "/" + label] = result
            if code:
                require(code == 1 and any(d.get("level") == "error" for d in diagnostics),
                        "unexpected compiler failure")
                result["local_error"] = local_error(diagnostics, text, site) if label == "original" else False
            else:
                mir = (work / "probe.mir").read_bytes()
                (base / (label + ".mir")).write_bytes(mir)
                result["target"] = selected(mir.decode(), method)
                result["mir_sha256"] = _sha(base / (label + ".mir"))
                rc, value, _ = run(pin, label + "-run", str(work / ("probe.exe" if os.name == "nt" else "probe")))
                result.update(exit=rc, agrees=rc == 0 and value == (expected + "\n").encode())
            save()
            return result

        for pin in (before, after):
            rc, info, _ = run(pin, "identity", "rustc", "-vV")
            require(rc == 0 and "release: " + pin in info.decode().splitlines()
                    and re.search(rb"(?m)^commit-hash: [0-9a-f]{40}$", info), "compiler mismatch")
        old = observe(before, "original", source)
        new = observe(after, "original", source)
        require(old.get("agrees") and old["target"].endswith(" as " + trait + ">::" + method),
                "baseline failed its trait or output contract")
        if not new["compiled"]:
            report["status"] = "compile_failure"
            if not new["local_error"]:
                save()
                return 2
        elif new["target"] == old["target"]:
            report["status"] = "stable" if new["agrees"] else "behavior_change"
            save()
            return 0 if new["agrees"] else 1
        else:
            report["status"] = "target_difference"
        save()
        for index, candidate in enumerate(replacements(source, site, trait)):
            label = f"candidate-{index}"
            checks = [observe(pin, label, candidate) for pin in (before, after)]
            if all(x.get("target") == old["target"] and x.get("agrees") for x in checks):
                require(_sha(path) == report["source_sha256"], "source drift")
                patch = difflib.unified_diff(source.splitlines(True), candidate.splitlines(True),
                                             "a/" + path.name, "b/" + path.name)
                (out / "candidate.patch").write_text("".join(patch))
                if new["compiled"]:
                    report["status"] = "redirected"
                report.update(validated=label, patch_sha256=_sha(out / "candidate.patch"))
                save()
                return 1
        return 2
