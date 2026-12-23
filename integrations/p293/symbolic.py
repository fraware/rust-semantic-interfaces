"""Recover only exact binary Option generators. No evaluation of arbitrary helper code."""
import re
from generate import attributes, functions
from derive import digest


def option_shape(expr, ty, structs):
    """Recognize independent draws behind the original Boolean branch."""
    match = re.fullmatch(r"Option<(\w+)>", ty)
    branch = re.fullmatch(r"ifkani::any\(\)\{Some\((.*)\)\}else\{None\}", expr)
    if not match or not branch:
        raise ValueError("unrecognized optional generator")
    payload = branch[1]
    if payload == "kani::any()":
        if not re.fullmatch(r"bool|[ui](?:8|16|32|64|128|size)|f(?:32|64)", match[1]):
            raise ValueError("unknown payload semantics")
        return
    record = re.fullmatch(r"(\w+)\{(.+)\}", payload)
    if not record or record[1] != match[1]:
        raise ValueError("noncanonical payload")
    fields, = structs.get(record[1], [])
    parts = record[2].rstrip(",").split(",")
    if not fields or parts != [f+":kani::any()" for f in fields]:
        raise ValueError("not independent field draws")


def recover(raw, name):
    """Return rewritten source for P29.2 and a provenance record for each substitution."""
    funcs = functions(raw)
    node, = funcs[name]
    structs = {}
    root = node
    while root.parent:
        root = root.parent
    for item in root.named_children:
        if item.type != "struct_item":
            continue
        body = item.child_by_field_name("body")
        if not body or body.type != "field_declaration_list":
            continue
        fields = [f for f in body.named_children if f.type == "field_declaration"]
        if not all(re.fullmatch(rb"bool|[ui](?:8|16|32|64|128|size)|f(?:32|64)",
                                f.child_by_field_name("type").text) for f in fields):
            continue
        structs.setdefault(item.child_by_field_name("name").text.decode(), []).append(
            [f.child_by_field_name("name").text.decode() for f in fields])
    edits, records = [], []
    for stmt in node.child_by_field_name("body").named_children:
        if stmt.type != "let_declaration":
            continue
        value = stmt.child_by_field_name("value")
        if value is None:
            continue
        text = re.sub(r"\s+", "", value.text.decode())
        helper = re.fullmatch(r"(\w+)\(\)", text)
        declared = stmt.child_by_field_name("type")
        source = value
        if helper and helper[1] in funcs:
            source, = funcs[helper[1]]
            if b"kani::any" not in source.text:
                continue
            if (source.parent != node.parent or source.child_by_field_name("parameters").text != b"()"
                    or any(a.startswith("#[") for a in attributes(source))
                    or not source.child_by_field_name("return_type")):
                raise ValueError("unsupported symbolic helper")
            ty = re.sub(r"\s+", "", source.child_by_field_name("return_type").text.decode())
            text = re.sub(r"\s+", "", source.child_by_field_name("body").text.decode())[1:-1]
        elif text.startswith("ifkani::any()") and declared:
            ty = re.sub(r"\s+", "", declared.text.decode())
        else:
            continue
        option_shape(text, ty, structs)
        pattern = stmt.child_by_field_name("pattern")
        if (pattern.type != "identifier" or b"let mut" in stmt.text or
                (declared and re.sub(r"\s+", "", declared.text.decode()) != ty)):
            raise ValueError("ambiguous generator binding")
        new = b"let "+pattern.text+b": "+ty.encode()+b" = kani::any();"
        edits.append((stmt.start_byte,stmt.end_byte,new))
        records.append(dict(binding=pattern.text.decode(), type=ty, line=stmt.start_point.row+1,
                            generator=source.start_point.row+1, sha256=digest(source.text)))
    for start,end,new in reversed(edits):
        raw = raw[:start]+new+raw[end:]
    return raw, records
