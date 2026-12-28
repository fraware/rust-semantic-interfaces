"""Experimental offline binding for one uniquely identifiable Cargo library call."""
import difflib
import json
from pathlib import Path
import re


def unique(items, description):
    values = list(items)
    if len(values) != 1:
        raise ValueError(f"expected one {description}, found {len(values)}")
    return values[0]


def target(mir, method):
    """Refuse multiple occurrences even if a second occurrence has unfamiliar syntax."""
    if not re.fullmatch(r"[a-zA-Z_]\w*", method):
        raise ValueError("invalid method")
    line = unique((s for s in mir.splitlines() if "::" + method + "(" in s), "call")
    match = re.match(r"\s*_\d+ = ([A-Za-z0-9_:<> ]+)::" + method + r"\(.*\) -> ", line)
    if not match:
        raise ValueError("unsupported call")
    return match[1]


def bind(root, messages, old_mir, new_mir, method):
    """Return a review diff for a warned trait to inherent transition, or None if unchanged.

    Caller must supply paired successful builds of the same trusted package and source,
    then recompile and verify the resulting diff before using it.
    """
    old = target(old_mir, method)
    new = target(new_mir, method)
    if old == new:
        return None
    match = re.fullmatch(r"<([\w:]+) as ([\w:]+)>", old)
    if not match or match[1] != new:
        raise ValueError("unsupported transition")
    trait = match[2]
    qualified = trait + "::" + method
    warnings = []
    for line in messages.splitlines():
        event = json.loads(line)
        if event.get("reason") != "compiler-message":
            continue
        msg = event["message"]
        if (msg.get("code") or {}).get("code") != "unstable_name_collisions":
            continue
        if any(c["level"] == "help" and ("\x60" + qualified + "(...)\x60") in c["message"]
               for c in msg["children"]):
            warnings.append(msg)
    warning = unique(warnings, "matching warning")
    span = unique((s for s in warning["spans"] if s["is_primary"]), "primary span")
    name = span["file_name"]
    if not re.fullmatch(r"src/(?:[\w-]+/)*[\w-]+\.rs", name):
        raise ValueError("unsupported source path")
    path = (Path(root) / name).resolve(strict=True)
    path.relative_to(Path(root).resolve())
    data = path.read_bytes()
    a, b = span["byte_start"], span["byte_end"]
    if not (0 < a < b and data[a:b] == method.encode() and data[b:b+2] == b"()"):
        raise ValueError("source mismatch or unsupported arguments")
    receiver = re.search(rb"(?:^|[ \t=(])([A-Za-z_][A-Za-z_0-9]*)\.$", data[:a])
    if not receiver or not data.endswith(b"\n") or b"\r" in data:
        raise ValueError("unsupported source")
    edited = data[:receiver.start(1)] + qualified.encode() + b"(&" + receiver[1] + b")" + data[b+2:]
    return "".join(difflib.unified_diff(data.decode().splitlines(True), edited.decode().splitlines(True),
                                        "a/" + name, "b/" + name))
