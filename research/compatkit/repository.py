"""Experimental offline planner for trusted paired Cargo rustc evidence.

Inputs must refer to the same unmodified library and enabled features. Outputs
are review candidates only. Rebuild and compare both targets before adoption.
"""
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import re

from tree_sitter import Language, Parser
import tree_sitter_rust

RUST = Language(tree_sitter_rust.language())
NAME = r"[A-Za-z_]\w*"


def one(items):
    values = list(items)
    if len(values) != 1:
        raise ValueError(f"expected a unique match, found {len(values)}")
    return values[0]


def calls(mir, method):
    """Keep multiplicity. Whole-library text alone cannot label identical sites."""
    found = []
    for line in mir.splitlines():
        if "::" + method not in line or " -> " not in line:
            continue
        match = re.match(r"\s*_\d+ = (.+?)::" + re.escape(method)
                         + r"(?:::<.*>)?\(.*\) -> ", line)
        if match:
            found.append(match[1])
    return sorted(found)


def warnings(messages, method):
    """Deduplicate identical macro spans while retaining conflicting suggestions."""
    sites = {}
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
            help_text = " ".join(c["message"] for c in msg["children"] if c["level"] == "help")
            path = one(re.findall(r"\x60((?:" + NAME + r"::)+" + method + r")\(\.\.\.\)\x60", help_text))
            key = (s["file_name"], s["byte_start"], s["byte_end"])
            if sites.setdefault(key, path) != path:
                raise ValueError("conflicting macro expansions")
    return sites


def expression(data, start, end):
    """Return byte boundaries for receiver and arguments, including turbofish.

    Rust macro token trees are opaque. Reparse only a complete enclosing
    delimited group as arguments, masking simple metavariables at equal width.
    """
    parser = Parser(RUST)
    root = parser.parse(data).root_node
    leaf = root.descendant_for_byte_range(start, end)
    groups = []
    node = leaf
    while node:
        if node.type == "field_expression" and node.child_by_field_name("field") == leaf:
            receiver = node.child_by_field_name("value")
            parent = node.parent
            if parent.type == "generic_function":
                parent = parent.parent
            if parent.type != "call_expression" or parent.has_error or receiver is None:
                raise ValueError("invalid invocation")
            args = parent.child_by_field_name("arguments")
            if data[receiver.end_byte:start].strip() != b".":
                raise ValueError("unsupported trivia")
            return receiver.start_byte, receiver.end_byte, args.start_byte, args.end_byte
        if node.type == "token_tree":
            groups.append(node)
        node = node.parent
    for group in groups:
        a, b = group.start_byte + 1, group.end_byte - 1
        if not (a <= start < end <= b):
            continue
        prefix = b"fn f(){ g("
        fragment = re.sub(rb"\$(?=[a-zA-Z_])", b"_", data[a:b])
        source = prefix + fragment + b"); }"
        shift = len(prefix) - a
        parsed = parser.parse(source).root_node
        if parsed.has_error:
            continue
        item = parsed.descendant_for_byte_range(start+shift, end+shift)
        while item and item.type not in ("field_expression", "token_tree"):
            item = item.parent
        if item and item.type == "field_expression":
            return tuple(i-shift for i in expression(source, start+shift, end+shift))
    raise ValueError("cannot map diagnostic to a complete call")


def proposals(root, sites, method):
    edits = {}
    for (name, a, b), path in sorted(sites.items()):
        if not re.fullmatch(r"(?:[\w-]+/)*[\w-]+\.rs", name):
            raise ValueError("unsupported path")
        src = (root / name).resolve(strict=True)
        src.relative_to(root.resolve())
        data, changes = edits.setdefault(name, (src.read_bytes(), []))
        if data[a:b] != method.encode() or not data.endswith(b"\n") or b"\r" in data:
            raise ValueError("stale span or unsupported source")
        first, last, opening, stop = expression(data, a, b)
        if changes and changes[-1][1] > first:
            raise ValueError("overlapping edits")
        changes.append((first, stop, path.encode() + data[b:opening+1],
                        data[first:last], data[opening+1:stop-1]))
    for mode, borrow in (("value", b""), ("shared", b"&"), ("mutable", b"&mut ")):
        diff = []
        for name, (original, changes) in edits.items():
            text = original
            for first, stop, head, receiver, args in reversed(changes):
                # Parentheses keep unary borrow outside arbitrary receiver expressions.
                if borrow and not re.fullmatch(rb"[\w.]+", receiver):
                    receiver = b"(" + receiver + b")"
                tail = b", " + args if args.strip() else args
                text = text[:first] + head + borrow + receiver + tail + b")" + text[stop:]
            diff.extend(difflib.unified_diff(original.decode().splitlines(True),
                                             text.decode().splitlines(True), "a/"+name, "b/"+name))
        yield mode, "".join(diff)


def decide(root, messages, before, after, method, policy):
    """after=None signifies a separately confirmed failed build, never a redirect."""
    if policy not in ("review", "preserve", "migrate") or not re.fullmatch(NAME, method):
        raise ValueError("invalid policy or method")
    old = calls(before, method)
    new = None if after is None else calls(after, method)
    sites = warnings(messages, method)
    result = dict(policy=policy, method=method, before=old, after=new, sites=len(sites),
                  decision="review", observation="unresolved")
    if not sites or len(old) != len(sites) or len(set(old)) != 1:
        return result, {}
    path = one(set(sites.values())).rsplit("::", 1)[0]
    if not old[0].endswith(" as " + path + ">"):
        return result, {}
    if new is not None:
        if new == old:
            result.update(observation="same_targets", decision="no_edit")
            return result, {}
        if len(new) != len(old) or len(set(new)) != 1:
            return result, {}
        result["observation"] = "target_difference"
    else:
        result["observation"] = "build_failed"
    if policy == "migrate":
        result["decision"] = "verify_migration"
    if policy != "preserve":
        return result, {}
    patches = dict(proposals(root, sites, method))
    result["decision"] = "validate_candidates"
    return result, patches


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "messages", "before", "out"):
        parser.add_argument("--"+name, type=Path, required=True)
    pair = parser.add_mutually_exclusive_group(required=True)
    pair.add_argument("--after", type=Path)
    pair.add_argument("--build-failed", action="store_true")
    parser.add_argument("--method", required=True)
    parser.add_argument("--policy", choices=("review", "migrate", "preserve"), default="review")
    args = parser.parse_args()
    args.out.mkdir(parents=True)
    try:
        report, patches = decide(args.root, args.messages.read_text(), args.before.read_text(),
                                 args.after.read_text() if args.after else None, args.method, args.policy)
    except (ValueError, KeyError, TypeError, OSError, AttributeError) as exc:
        report, patches = dict(decision="review", error=str(exc)), {}
    report["patches"] = {}
    for mode, diff in patches.items():
        data = diff.encode()
        (args.out / (mode+".patch")).write_bytes(data)
        report["patches"][mode] = hashlib.sha256(data).hexdigest()
    (args.out / "plan.json").write_text(json.dumps(report, indent=2)+"\n")
    return 2 if report["decision"] == "review" else 0


if __name__ == "__main__":
    raise SystemExit(main())
