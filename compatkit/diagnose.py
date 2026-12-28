"""Conservative MSRV diagnosis for one new, directly editable Clippy site."""
from __future__ import annotations

import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import tomllib

from .behavior import matched
from .runner import _execute, _sha


def require(ok, message):
    if not ok:
        raise ValueError(message)


def inventory(root):
    """Fingerprint a standalone source tree, excluding top-level build and VCS state."""
    result = {}
    for folder, dirs, files in os.walk(root, onerror=_raise):
        here = Path(folder)
        if here == root:
            dirs[:] = [d for d in dirs if d not in {".git", "target"}]
        for name in dirs + files:
            p = here / name
            require(not p.is_symlink(), f"symlink outside supported scope: {p}")
        for name in files:
            p = here / name
            require(p.is_file(), f"non-regular input: {p}")
            result[p.relative_to(root).as_posix()] = _sha(p)
    return result


def _raise(error):
    raise error


def manifest_patch(raw, floor):
    """Make one insertion and require that its TOML meaning is exactly the policy."""
    old = tomllib.loads(raw)
    pkg = old.get("package")
    require(isinstance(pkg, dict) and "workspace" not in old and "workspace" not in pkg,
            "only standalone packages are supported")
    require("rust-version" not in pkg, "existing rust-version policy needs manual review")
    headers = list(re.finditer(r"(?m)^\[package\][ \t]*(?:#[^\r\n]*)?(\r?\n)", raw))
    require(len(headers) == 1, "expected one ordinary [package] header")
    header, = headers
    require(raw.endswith("\n"), "manifest missing final newline")
    value = floor.removesuffix(".0")
    new = raw[:header.end()] + f'rust-version = "{value}"' + header[1] + raw[header.end():]
    pkg["rust-version"] = value
    require(tomllib.loads(new) == old, "manifest change exceeded policy")
    return new


def parse_cargo(raw, exit_code):
    """Separate completed builds from crashes, malformed streams and setup failures."""
    events = [json.loads(line) for line in raw.splitlines() if line.strip()]
    require(events and all(isinstance(e, dict) for e in events), "invalid Cargo stream")
    final = [e for e in events if e.get("reason") == "build-finished"]
    require(exit_code in (0, 101) and len(final) == 1
            and final[0].get("success") is (exit_code == 0), "incomplete Cargo build")
    errors = _source_errors(events)
    require(bool(errors) == bool(exit_code), "unclassified Cargo outcome")
    if not errors:
        require(any(e.get("reason") == "compiler-artifact" for e in events), "missing artifact")
    return errors


def _source_errors(events):
    """Match legacy abort counts to prior errors of the same Cargo target."""
    pending = {}
    errors = []
    for event in events:
        if event.get("reason") != "compiler-message":
            continue
        msg = event["message"]
        require(isinstance(msg, dict), "invalid Cargo diagnostic")
        if msg["level"] != "error":
            continue
        key = (event.get("package_id"), json.dumps(event.get("target"), sort_keys=True))
        abort = re.fullmatch(r"aborting due to (?:(1 )?previous error|([2-9]|[1-9]\d+) previous errors)",
                             msg.get("message", ""))
        if abort:
            count = int(abort[2] or 1)
            require(msg.get("code", False) is None and msg.get("spans") == []
                    and msg.get("children") == [] and key[0] and event.get("target")
                    and pending.get(key, 0) >= count, "unmatched compiler summary")
            pending[key] -= count
            continue
        require(msg.get("spans") and (isinstance(msg.get("code"), dict) or msg.get("code", False) is None),
                "unclassified compiler error")
        pending[key] = pending.get(key, 0) + 1
        errors.append(msg)
    return errors


def _bounds(span, insertion=False):
    lo, hi = span["byte_start"], span["byte_end"]
    require(type(lo) is int and type(hi) is int and 0 <= lo <= hi and (insertion or lo < hi), "invalid source span")
    return lo, hi


def single_edit(errors, files):
    """Accept one suggestion child at one site, deduplicating identical target builds."""
    edits = set()
    for error in errors:
        code = (error.get("code") or {}).get("code", "")
        require(code.startswith("clippy::"), f"unexpected diagnostic {code}")
        sites = [s for s in error["spans"] if s["is_primary"] is True]
        groups = [[s for s in child["spans"] if s.get("suggested_replacement") is not None]
                  for child in error["children"]]
        groups = [g for g in groups if g]
        require(len(sites) == 1 and len(groups) == 1, f"{code} needs one site and one suggestion")
        primary = sites[0]
        name = primary["file_name"]
        lo, hi = _bounds(primary)
        require(name in files and name.endswith(".rs") and not primary.get("expansion"),
                "expected direct local Rust source")
        parts = []
        cursor = lo
        for change in sorted(groups[0], key=lambda part: _bounds(part, True)):
            start, end = _bounds(change, True)
            replacement = change["suggested_replacement"]
            require(change["file_name"] == name and not change.get("expansion")
                    and change.get("suggestion_applicability") == "MachineApplicable"
                    and isinstance(replacement, str) and cursor <= start <= end
                    and (start < end or replacement and parts and parts[0][:2] == (lo, hi)
                         and change.get('line_end') == primary['line_start'])
                    and (end <= hi or change.get("line_end") == primary.get("line_start")
                         and parts and parts[0][:2] == (lo, hi))
                    and (not parts or start > parts[-1][0]),
                    "ambiguous, overlapping or out-of-site replacement")
            parts.append((start, end, replacement))
            cursor = end
        hi = max(hi, cursor)
        edits.add((code, name, primary["line_start"], primary["column_start"], lo, hi, tuple(parts)))
    require(len(edits) == 1, "expected exactly one distinct new Clippy edit")
    return edits.pop()


def apply_parts(data, lo, hi, parts):
    """Use original UTF-8 byte offsets, retaining output intervals for attribution."""
    require(0 <= lo < hi <= len(data), "invalid primary extent")
    cursor = lo
    buf = bytearray(data[:lo])
    ranges = []
    for start, end, replacement in parts:
        require(cursor <= start <= end <= hi, "invalid edit ordering")
        data[cursor:start].decode()
        data[start:end].decode()
        buf.extend(data[cursor:start])
        left = len(buf)
        buf.extend(replacement.encode())
        if len(buf) > left:
            ranges.append((left, len(buf)))
        cursor = end
    data[cursor:hi].decode()
    buf.extend(data[cursor:hi])
    result = bytes(buf) + data[hi:]
    require(result != data, "empty change")
    return result, (lo, len(buf)), ranges


def verify_floor(errors, name, site, ranges, changed=b""):
    """Each primary span must intersect a replacement in the transformed expression."""
    for error in errors:
        code = (error.get("code") or {}).get("code")
        literal = changed[site[0]:site[1]]
        syntax = (error.get("code", False) is None and literal.startswith(b'c"')
                  and (error.get("message") == "prefix `c` is unknown" or
                       error.get("message", "").startswith("expected ") and "found" in error["message"]))
        require(syntax or code in {"E0658", "E0599", "E0425", "E0432"},
                "unexpected floor error code")
        spans = [s for s in error["spans"] if s["is_primary"] is True]
        require(spans, "missing floor location")
        for span in spans:
            start, end = _bounds(span)
            require(span["file_name"] == name and not span.get("expansion")
                    and site[0] <= start < end <= site[1]
                    and any(start < b and a < end for a, b in ranges),
                    "floor failure outside suggestion")


def diagnose_crate(manifest, floor, before, after, out):
    """Run native checks on isolated copies. Publish a patch only after validation."""
    pins = (floor, before, after)
    require(all(re.fullmatch(r"[1-9]\d*\.\d+\.\d+", p) for p in pins), "use X.Y.Z releases")
    versions = [tuple(map(int, p.split("."))) for p in pins]
    require(versions[0] <= versions[1] < versions[2], "expected floor <= before < after")
    manifest = manifest.resolve(strict=True)
    root = manifest.parent
    out = out.resolve()
    require(manifest.name == "Cargo.toml" and not out.is_relative_to(root),
            "supply Cargo.toml and a new output directory outside the package")
    require(not any((p / "Cargo.toml").exists() for p in root.parents),
            "nested package needs workspace review")
    files = inventory(root)
    require(not any(k.endswith("/Cargo.toml") for k in files), "nested packages unsupported")
    require("Cargo.lock" in files, "commit or generate a Cargo.lock first")
    raw = manifest.read_bytes().decode()
    candidate = manifest_patch(raw, floor)
    out.mkdir(parents=True)
    record = dict(schema_version=1, inputs=files, floor=floor, before=before, after=after,
                  commits={}, commands={}, status="incomplete")

    def save():
        (out / "diagnosis.json").write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")

    def run(label, pin, crate, *command):
        env = dict(os.environ, RUSTUP_TOOLCHAIN=pin, CARGO_TERM_COLOR="never")
        result = _execute(command, cwd=crate, env=env, output=out / "logs" / pin / label, timeout=180)
        record["commands"][label] = dict(result, toolchain=pin)
        save()
        require(not result["timed_out"] and not result["spawn_error"], f"{label} failed to run")
        require(result["stdout_bytes"] <= 64 * 1024 * 1024, f"{label} output exceeds 64 MiB")
        return (out / result["stdout"]).read_bytes(), result["exit_code"]

    def cargo(label, pin, crate, action):
        extra = ("--", "-D", "warnings") if action == "clippy" else ()
        # Cargo's JSON mode does not cover output from executed test binaries.
        fmt = () if action == "test" else ("--message-format=json",)
        data, status = run(label, pin, crate, "cargo", action, "--offline", "--locked",
                           "--all-targets", *fmt, "--target-dir",
                           str(crate.parent / ("build-" + label)), *extra)
        if action == "test":
            require(status == 0, f"{label} tests failed, inspect {out / 'logs' / pin}")
            return []
        errors = parse_cargo(data, status)
        if errors and label not in {"original-after", "suggestion-floor"}:
            raise ValueError(f"{label} failed, inspect {out / 'logs' / pin}")
        return errors

    save()
    with tempfile.TemporaryDirectory(prefix="compat-diagnose-") as tmp:
        def copy(name):
            dest = Path(tmp) / name
            for key in files:
                (dest / key).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(root / key, dest / key)
            require(inventory(dest) == files, "source changed during copy")
            return dest

        original = copy("original")
        for pin in dict.fromkeys(pins):
            data, rc = run("identity-" + pin, pin, original, "rustc", "-vV")
            ident = data.decode()
            sha, = re.findall(r"(?m)^commit-hash: ([0-9a-f]{40})$", ident)
            require(rc == 0 and "release: " + pin in ident.splitlines(), "compiler identity mismatch")
            record["commits"][pin] = sha
        require(len(set(record["commits"].values())) == len(set(pins)), "duplicate compiler")
        cargo("original-floor", floor, original, "test")
        cargo("original-before", before, original, "clippy")
        errors = cargo("original-after", after, original, "clippy")
        require(inventory(original) == files, "baseline input drift")
        if not errors:
            record["status"] = "no_new_failure"
            save()
            print("Both Clippy runs passed. No repair proposed.")
            return 1
        code, name, line, col, lo, hi, parts = single_edit(errors, files)
        changed, site, ranges = apply_parts((original / name).read_bytes(), lo, hi, parts)
        replacement = changed[site[0]:site[1]].decode()
        record.update(lint=code, file=name, line=line, column=col, suggestion=replacement,
                      edits=parts, replacement_ranges=ranges, edited_sha256=hashlib.sha256(changed).hexdigest())
        registered = {}
        for pin in (before, after):
            data, rc = run("registry-" + pin, pin, original, "clippy-driver", "-W", "help")
            names = {cols[0].replace("-", "_") for row in data.decode().splitlines()
                     if len(cols := row.split()) >= 3 and cols[0].startswith("clippy::")
                     and cols[1] in {"allow", "warn", "deny", "forbid"}}
            require(rc == 0 and "clippy::len_zero" in names, "unrecognized driver registry")
            registered[pin] = code in names
        require(registered[after], "diagnostic absent from current driver registry")
        record["registered"] = registered
        transition = ("The lint was registered on both releases." if registered[before] else
                      f"The lint was absent from the {before} registry and present on {after}.")
        suggested = copy("suggestion")
        src = suggested / name
        src.write_bytes(changed)
        edited = inventory(suggested)
        cargo("suggestion-after", after, suggested, "clippy")
        behavior = matched(run, original, suggested, after, Path(tmp))
        record["behavior"] = behavior
        print(f"Suggested edit on {after}: {behavior['status']} {behavior['failed']}")
        save()
        rejected = cargo("suggestion-floor", floor, suggested, "check")
        require(inventory(suggested) == edited, "suggestion input drift")
        if not rejected:
            if behavior["status"] == "regression":
                record["status"] = "behavior_regression"
                save()
                return 1
            record["status"] = "suggestion_compiles_at_floor"
            save()
            print(f"{code} at {name}:{line}:{col}. Suggestion compiled on {floor}. No MSRV patch.")
            return 1
        verify_floor(rejected, name, site, ranges, changed)
        codes = sorted({(e["code"] or {}).get("code", "") for e in rejected})
        record["floor_errors"] = codes
        repaired = copy("policy")
        (repaired / "Cargo.toml").write_bytes(candidate.encode())
        expected = {**files, "Cargo.toml": _sha(repaired / "Cargo.toml")}
        for label, pin, action in (("floor", floor, "test"), ("before", before, "clippy"),
                                   ("after", after, "clippy"), ("new-tests", after, "test")):
            cargo("policy-" + label, pin, repaired, action)
            require(inventory(repaired) == expected, "repair input drift")
        require(inventory(root) == files, "original checkout changed")
        patch = "".join(difflib.unified_diff(raw.splitlines(True), candidate.splitlines(True),
                                             "a/Cargo.toml", "b/Cargo.toml"))
        path = out / "candidate.patch"
        record.update(status="validated_candidate", patch_sha256=hashlib.sha256(patch.encode()).hexdigest())
        summary = (f"{code} at {name}:{line}:{col}\n"
                   f"Clippy with warnings denied passed on {before} and failed on {after}.\n"
                   f"{transition}\n"
                   f"Clippy suggested {replacement!r}. That edit passed Clippy on {after} "
                   f"and failed on Rust {floor} with {', '.join(c or 'uncoded syntax error' for c in codes)}.\n"
                   f"Suggested edit tests on {after}: {behavior['status']} {behavior['failed']}\n"
                   f"Declaring the supplied Rust floor passed both Clippy checks and cargo test "
                   f"on {floor} and {after}. Review candidate.patch. Checkout unchanged.\n")
        (out / "diagnosis.txt").write_text(summary)
        save()
        path.write_bytes(patch.encode())
        print(summary, end="")
        return 0
