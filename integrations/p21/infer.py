"""Post-freeze ablation for incomplete qualification help. Never edits raw logs."""
import json
import re
from compatkit.repository import NAME, calls, one, proposals


def infer(root, messages, old, new, method, policy):
    """Infer a source binding only under a unique-call assumption.

    Rustc text can abbreviate or rename paths. Returned spellings remain
    hypotheses until both compilers and independent tests validate them.
    """
    if not re.fullmatch(NAME, method) or policy not in ("review", "preserve", "migrate"):
        raise ValueError("invalid registration")
    original = one(calls(old, method))
    current = one(calls(new, method)) if new is not None else None
    match = re.fullmatch(r"<[^<>]+ as ((?:" + NAME + r"::)*" + NAME + r")>", original)
    if not match:
        raise ValueError("no simple trait path")
    path = match[1] + "::" + method
    spans = set()
    for line in messages.splitlines():
        event = json.loads(line)
        if event.get("reason") != "compiler-message":
            continue
        msg = event["message"]
        if (msg.get("code") or {}).get("code") != "unstable_name_collisions":
            continue
        for s in msg["spans"]:
            if not s["is_primary"]:
                continue
            row = one(s["text"])
            if row["text"][row["highlight_start"]-1:row["highlight_end"]-1] != method:
                continue
            for child in msg["children"]:
                if child["level"] == "help":
                    names = re.findall(r"\x60([\w:]+)\(\.\.\.\)\x60", child["message"])
                    if any(n != method and n != path and not (
                            (n.endswith("::"+path) and path.count("::") == 1) or
                            (path.endswith("::"+n) and n.count("::") == 1)) for n in names):
                        raise ValueError("conflicting help")
            spans.add((s["file_name"], s["byte_start"], s["byte_end"]))
    slot = one(spans)
    record = dict(span=slot, original=original, current=current, path=path, policy=policy)
    if original == current or policy != "preserve":
        return record, {}
    return record, dict(proposals(root, {slot: path}, method))
