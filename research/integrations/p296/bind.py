"""Discover edits in complete Rust files. Unsupported inputs are invalidations."""
import hashlib
import re
import json
import subprocess
from pathlib import Path
from generate import PARSER, attributes, walk


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def identity(obj):
    return sha(json.dumps(obj, sort_keys=True, separators=(",",":")).encode())


def inventory(data):
    tree = PARSER.parse(data)
    if tree.root_node.has_error or b"P296_" in data:
        raise ValueError("unparsed Rust or marker collision")
    items, proofs = {}, {}
    for fn in walk(tree.root_node):
        if fn.type != "function_item":
            continue
        key = fn.child_by_field_name("name").text.decode()
        parent = fn.parent
        while parent:
            if parent.type == "mod_item":
                key = parent.child_by_field_name("name").text.decode()+"::"+key
            if parent.type == "impl_item":
                header = parent.text[:parent.child_by_field_name("body").start_byte-parent.start_byte]
                key = header.decode().strip()+"::"+key
            parent = parent.parent
        if key in items:
            raise ValueError("duplicate identity "+key)
        items[key] = fn
        if "#[kani::proof]" in attributes(fn):
            proofs[key] = fn
    return items, proofs


def immediate_blocks(node):
    for child in node.named_children:
        if child.type == "block":
            yield child
        else:
            yield from immediate_blocks(child)


def outside(node, blocks):
    chunks = []
    pos = node.start_byte
    for block in blocks:
        if block.start_byte < pos:
            raise ValueError("nested or overlapping functions")
        chunks.append(node.text[pos-node.start_byte:block.start_byte-node.start_byte])
        pos = block.end_byte
    chunks.append(node.text[pos-node.start_byte:])
    return chunks


def edits(a, b):
    """Descend only when everything outside paired child blocks is identical."""
    if a.text == b.text:
        return
    left, right = list(immediate_blocks(a)), list(immediate_blocks(b))
    if left and outside(a,left) == outside(b,right):
        for x,y in zip(left,right,strict=True):
            yield from edits(x,y)
    else:
        yield a,b


def bind(before, after):
    """Both maps contain whole source files, including unmodified harnesses."""
    if before.keys() != after.keys():
        raise ValueError("file inventory changed")
    locations, harnesses, probes = [], {}, dict(before)
    for path in sorted(before):
        data, other = before[path], after[path]
        left, proofs = inventory(data)
        right, targets = inventory(other)
        if list(left)!=list(right) or list(proofs)!=list(targets):
            raise ValueError("function inventory changed")
        for key in proofs:
            if key in harnesses:
                raise ValueError("ambiguous harness "+key)
            harnesses[key] = path
        if data == other:
            continue
        spans, replacements = [], []
        for key, fn in left.items():
            dest = right[key]
            if fn.text == dest.text:
                continue
            if key in proofs or any("test" in a or "kani" in a for a in attributes(fn)):
                raise ValueError("edited test or proof")
            body = fn.child_by_field_name("body")
            for old,new in edits(body,dest.child_by_field_name("body")):
                tag = "P296_SITE_"+str(len(locations))
                locations.append(dict(file=path,function=key,tag=tag,
                                     old=old.start_byte,new=new.start_byte,
                                     old_line=old.start_point.row+1,new_line=new.start_point.row+1))
                spans.append((old.start_byte,old.end_byte,new.text))
                replacements.append((old.start_byte+1,b' kani::cover!(true, "' + tag.encode() + b'"); '))
        # Replay every edit exactly. This catches changes to guards outside a
        # selected span, signatures, attributes, constants and unbound files.
        replay = data
        for start,end,content in sorted(spans,reverse=True):
            replay = replay[:start]+content+replay[end:]
        if replay != other:
            raise ValueError("unaccounted source changes in "+path)
        for pos,mark in sorted(replacements,reverse=True):
            data = data[:pos]+mark+data[pos:]
        probes[path] = data
    if not locations or not harnesses:
        raise ValueError("no edits or harnesses")
    facts = dict(sites=locations,harnesses=harnesses)
    for label, files in (("old",before),("new",after),("probe",probes)):
        facts[label] = {p:sha(raw) for p,raw in files.items()}
    return facts,probes


def git(root,*args):
    return subprocess.check_output(["git",*args],cwd=root,timeout=90)


def revisions(root, revision):
    """Read tracked blobs directly. Refuse non-Rust changes and mode drift."""
    if not re.fullmatch("[0-9a-f]{40}",revision):
        raise ValueError("expected full commit")
    parent = git(root,"rev-parse",revision+"^").decode().strip()
    def tree(rev):
        result = {}
        for record in git(root,"ls-tree","-rz",rev).split(b"\0"):
            if not record:
                continue
            meta,path = record.split(b"\t",1)
            mode,kind,oid = meta.split()
            result[path.decode()] = (mode.decode(),oid.decode())
        return result
    old,new = tree(parent),tree(revision)
    if old.keys()!=new.keys():
        raise ValueError("changed repository inventory")
    changed = sorted(p for p in old if old[p]!=new[p])
    if not changed or any(not p.endswith(".rs") or old[p][0]!=new[p][0]
                          or old[p][0]!="100644" for p in changed):
        raise ValueError("unsupported repository delta")
    return parent,changed,identity(old),identity(new)


def standalone(root, revision):
    """One historical file, with upstream proofs, compiled as a standalone crate."""
    parent,changed,left,right = revisions(root,revision)
    if len(changed)!=1:
        raise ValueError("standalone mode needs one file")
    path = changed[0]
    old = {path:git(root,"show",parent+":"+path)}
    new = {path:git(root,"show",revision+":"+path)}
    facts,marked = bind(old,new)
    facts.update(parent=parent,revision=revision,trees=[left,right])
    return facts, {k:v[path] for k,v in (("old",old),("new",new),("probe",marked))}


if __name__=="__main__":
    import sys
    print(json.dumps(standalone(Path(sys.argv[1]),sys.argv[2])[0],indent=2))
