"""Instrument syntactic branch entry and assertion sites without changing guards."""
from generate import functions, walk


def instrument(source, name):
    root, = functions(source)[name]
    edits = {}
    for node in walk(root):
        if node.type == "if_expression":
            block = node.child_by_field_name("consequence")
            edits[block.start_byte+1] = "then"
        if node.type == "macro_invocation" and node.text.startswith((b"assert!", b"assert_eq!")):
            if node.parent.type == "expression_statement":
                edits[node.start_byte] = "assert"
    end = root.child_by_field_name("body").end_byte-1
    edits[end] = "end"
    for pos,kind in sorted(edits.items(),reverse=True):
        probe = f'\n kani::cover!(true, "P27 {name} {kind} {pos}");\n'
        source = source[:pos]+probe.encode()+source[pos:]
    return source
