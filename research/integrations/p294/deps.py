"""Candidate dependencies for flat, reviewed Rust modules. Never authorizes reuse."""
from hashlib import sha256
from generate import PARSER, attributes, walk


def digest(data):
    return sha256(data).hexdigest()


def names(node):
    if node is None:
        return set()
    return {t.text.decode() for t in walk(node)
            if t.type in {"identifier", "type_identifier", "shorthand_field_identifier"}}


def expand(seeds, edges):
    seen = set()
    todo = list(seeds)
    while todo:
        key = todo.pop()
        if key not in seen:
            seen.add(key)
            todo.extend(edges.get(key, ()))
    return seen


def guards(site, body):
    """Report lexical guards and preceding assumptions, retaining their locations."""
    parent = site.parent
    while parent and parent != body:
        field = {"if_expression": "condition", "while_expression": "condition",
                 "for_expression": "value", "match_expression": "value",
                 "match_arm": "pattern"}.get(parent.type)
        if field:
            yield parent.child_by_field_name(field)
        parent = parent.parent
    for node in walk(body):
        if (node.type == "call_expression" and node.end_byte <= site.start_byte
                and node.child_by_field_name("function").text == b"kani::assume"):
            yield node


def bindings(body):
    # Union assignments including back edges. Shadowing can introduce extra edges.
    links = {}
    for node in walk(body):
        if node.type in {"let_declaration", "for_expression"}:
            left, right = "pattern", "value"
        elif node.type in {"assignment_expression", "compound_assignment_expr"}:
            left, right = "left", "right"
        else:
            continue
        for var in names(node.child_by_field_name(left)):
            links.setdefault(var, set()).update(names(node.child_by_field_name(right)))
    return links


def analyze(data):
    tree = PARSER.parse(data)
    if tree.root_node.has_error:
        raise ValueError("unparsed Rust")
    items, tests, harnesses = {}, {}, {}
    for node in walk(tree.root_node):
        if node.type not in {"function_item", "const_item", "struct_item"}:
            continue
        key = node.child_by_field_name("name").text.decode()
        if key in items or key in harnesses:
            raise ValueError("ambiguous item " + key)
        attrs = set(attributes(node))
        if "#[test]" in attrs or "#[kani::proof]" in attrs:
            harnesses[key] = node
            if "#[test]" in attrs:
                tests[key] = node
        else:
            items[key] = node

    edges = {}
    for key, node in items.items():
        # Count callees, not same-named local parameters like sex_index.
        refs = {n.text.decode() for n in walk(node)
                if n.type in {"identifier", "type_identifier"} and n.text.decode() in items
                and items[n.text.decode()].type != "function_item"}
        for n in walk(node):
            if n.type == "call_expression":
                refs.update(names(n.child_by_field_name("function")))
        edges[key] = sorted((refs & items.keys()) - {key})

    sites = {}
    for key, node in harnesses.items():
        body = node.child_by_field_name("body")
        local = bindings(body)
        index = 0
        for site in walk(body):
            if site.type != "macro_invocation" or site.child_by_field_name("macro").text not in (
                    b"assert", b"assert_eq", b"assert_ne"):
                continue
            index += 1
            predicates = list(guards(site, body))
            entry = dict(native=key in tests, start=site.start_byte, end=site.end_byte,
                         line=site.start_point.row + 1,
                         guards=[p.start_point.row + 1 for p in predicates])
            for role, roots in (("data", [site]), ("control", predicates)):
                seeds = set().union(*(names(p) for p in roots))
                direct = expand(seeds, local) & items.keys()
                entry[role] = sorted(expand(direct, edges))
                entry[role + "_roots"] = sorted(direct)
            sites[f"{key}/{index}"] = entry
    return dict(edges=edges, sites=sites,
                hashes={k: digest(n.text) for k, n in items.items()}), tests
