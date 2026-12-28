"""Discover direct source proofs in tracked Rust library files, without editing them."""
import argparse
import json
from pathlib import Path
import re
import subprocess

from generate import attributes, walk
from obligation import _parse, emit
from derive import digest
from refine import helpers


def cargo_libraries(root):
    data = subprocess.check_output(
        ["cargo", "metadata", "--no-deps", "--format-version", "1"],
        cwd=root, timeout=90)
    packages = {}
    for package in json.loads(data)["packages"]:
        base = Path(package["manifest_path"]).parent
        if base.is_relative_to(root):
            libs = [Path(t["src_path"]) for t in package["targets"]
                    if set(t["kind"]) & {"lib", "rlib"}]
            packages[base] = (package["name"], libs)
    return packages


def sites(node):
    """Report lexical context, including earlier calls which might affect state.

    These are candidates, not a causal or alias analysis. Preserve call positions.
    """
    calls, found = [], []
    for item in walk(node):
        if item.type not in ("call_expression", "macro_invocation"):
            continue
        name = item.child_by_field_name("macro" if item.type == "macro_invocation"
                                        else "function").text.decode()
        if (item.type == "macro_invocation" and name in ("assert", "assert_eq", "assert_ne")
                or item.type == "call_expression" and name == "kani::assert"):
            found.append(dict(line=item.start_point.row+1, expression=item.text.decode(),
                              preceding_calls=list(calls)))
        elif not name.startswith("kani::"):
            calls.append([item.start_point.row+1, name])
    return found


def discover(root, *, fallback=None):
    packages = cargo_libraries(root)
    files = subprocess.check_output(["git", "ls-files", "-z", "--", "*.rs"],
                                    cwd=root).decode().split("\0")
    for rel in sorted(filter(None, files)):
        path = root/rel
        if path.is_symlink() or not path.resolve().is_relative_to(root) or not path.is_file():
            yield {"source": rel, "unresolved": "unsafe or missing file"}, None
            continue
        raw = path.read_bytes()
        if not re.search(rb"kani\s*::\s*proof\b", raw):
            continue
        try:
            tree, _ = _parse(raw)
        except ValueError as exc:
            yield {"source": rel, "unresolved": str(exc)}, None
            continue
        base = next((p for p in path.parents if (p/"Cargo.toml").is_file()), None)
        package, libs = packages.get(base, (None, []))
        count = 0
        for node in walk(tree.root_node):
            if node.type != "function_item":
                continue
            attrs = list(attributes(node))
            if not any(re.search(r"\bkani\s*::\s*proof\b", a) for a in attrs):
                continue
            count += 1
            name = node.child_by_field_name("name").text.decode()
            entry = dict(source=rel, harness=name, package=package, line=node.start_point.row+1,
                         source_sha256=digest(raw), sites=sites(node))
            try:
                if len(libs) != 1 or not path.is_relative_to(libs[0].parent):
                    raise ValueError("outside unique library source tree")
                lib = libs[0]
                if lib.is_symlink() or not lib.resolve().is_relative_to(root):
                    raise ValueError("external library root")
                # An inline proof module can import its parent. A standalone
                # proof file must use explicit crate imports for relocation.
                if node.parent.type == "source_file" and path != lib:
                    host = lib
                    imports = [n.text for n in node.parent.named_children
                               if n.type == "use_declaration"]
                    if not imports or any(b"super::" in s or b"self::" in s for s in imports):
                        raise ValueError("unresolved file scope")
                elif node.parent.type == "declaration_list":
                    if node.parent.parent.type != "mod_item" or node.parent.parent.parent.type != "source_file":
                        raise ValueError("nested or non-module scope")
                    host = path
                else:
                    host = path
                entry["host"] = str(host.relative_to(root))
                if any("stub" in a or "contract" in a or "panic" in a for a in attrs):
                    raise ValueError("nonordinary verification semantics")
                try:
                    meta, program = emit(raw, name)
                except ValueError as exc:
                    if fallback is None:
                        raise
                    entry["original_error"] = str(exc)
                    meta, program = fallback(raw, name)
                    entry["shapes"] = meta["shapes"]
                if len(meta["assertions"]) != len(entry["sites"]):
                    raise ValueError("assertion sites lost")
                key = "p29_"+digest(f"{rel}:{name}".encode())[:16]
                program = program.replace("mod p28_auto {", "mod "+key+" {", 1)
                local = helpers(node)
                if local:
                    marker = "    fn run"
                    if program.count(marker) != 1:
                        raise ValueError("ambiguous helper insertion")
                    program = program.replace(marker, "\n".join(local.values())+"\n"+marker, 1)
                    entry["helpers"] = {k: digest(v.encode()) for k,v in local.items()}
                entry.update(key=key, inputs=meta["inputs"], program=digest(program.encode()))
            except (ValueError, KeyError) as exc:
                entry["unresolved"] = str(exc)
                program = None
            yield entry, program
        if not count:
            yield {"source": rel, "unresolved": "proof text without direct harness"}, None


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    args = parser.parse_args()
    print(json.dumps([entry for entry, _ in discover(args.checkout.resolve())], indent=2))
