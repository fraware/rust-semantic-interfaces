"""First-visit probes for one edited Rust block. Never returns a cache authorization."""
from generate import PARSER, walk, attributes
from hashlib import sha256


def digest(data):
    return sha256(data).hexdigest()


def functions(data):
    root = PARSER.parse(data).root_node
    if root.has_error:
        raise ValueError("unparsed")
    result = {}
    for node in walk(root):
        if node.type == "function_item":
            key = node.child_by_field_name("name").text.decode()
            if key in result:
                raise ValueError("duplicate function")
            result[key] = node
    return result


def compare(before, after):
    """Match complete prefix and suffix, excluding exactly one block interior."""
    left, right = functions(before), functions(after)
    if left.keys() != right.keys():
        raise ValueError("inventory")
    changed = [key for key in left if left[key].text != right[key].text]
    if len(changed) != 1:
        raise ValueError("expected one changed function")
    key = changed[0]
    if list(attributes(left[key])) or list(attributes(right[key])):
        raise ValueError("attributed function")
    for a in sorted((n for n in walk(left[key]) if n.type == "block"),
                    key=lambda n: len(n.text)):
        start, stop = a.start_byte+1, a.end_byte-1
        end = stop+len(after)-len(before)
        if before[:start] != after[:start] or before[stop:] != after[end:]:
            continue
        if not any(n.type == "block" and n.start_byte+1 == start and n.end_byte-1 == end
                   for n in walk(right[key])):
            continue
        return key, a, after[start:end]
    raise ValueError("no single block")


def probe(before, after, *, first_call=False):
    """Preserve the prefix up to the first changed block. Cut competing paths
    only for a terminal, top-level two-arm conditional in a nonrecursive leaf.
    This optimization is restricted to the reviewed single-call fixtures.
    """
    key, block, _ = compare(before, after)
    if b"P295_" in before or b"P295_" in after:
        raise ValueError("marker collision")
    body = functions(before)[key].child_by_field_name("body")
    changes = [(block.start_byte+1, b' kani::cover!(true, "P295_ENTER"); ')]
    cut = False
    if first_call and len(body.named_children) == 1:
        branch = body.named_children[0]
        if branch.type == "expression_statement":
            branch = branch.named_children[0]
        if branch.type == "if_expression":
            other = branch.child_by_field_name("alternative")
            if other and other.named_children[-1].type == "block":
                arms = (branch.child_by_field_name("consequence"), other.named_children[-1])
                if any(arm.byte_range == block.byte_range for arm in arms):
                    # Report both arms. Termination here invalidates later-call inference.
                    changes = [(arm.start_byte+1, b' kani::cover!(true, "P295_' +
                                (b'ENTER' if arm.byte_range == block.byte_range else b'OTHER') +
                                b'"); kani::assume(false); ') for arm in arms]
                    cut = True
    data = before
    for pos, insert in sorted(changes, reverse=True):
        data = data[:pos] + insert + data[pos:]
    return data, dict(function=key, line=block.start_point.row+1, cut=cut,
                      before=digest(before), after=digest(after), probe=digest(data))


def relational(before, after, representation):
    """Compare pure, total, copyable tail expressions in the original harness domain."""
    _, block, new = compare(before, after)
    start, stop = block.start_byte+1, block.end_byte-1
    old = before[start:stop]
    if representation not in ("option_f32", "f32", "eq"):
        raise ValueError("unknown representation")
    suffix = {"option_f32": b".map(f32::to_bits)", "f32": b".to_bits()", "eq": b""}[representation]
    if b"p295_" in before+after:
        raise ValueError("identifier collision")
    ty = {"option_f32": b": Option<f32>", "f32": b": f32", "eq": b""}[representation]
    expr = (b' let p295_old' + ty + b' = {' + old + b'}; let p295_new' + ty + b' = {' + new +
            b'}; kani::cover!(true, "P295_COMPARE"); assert!(p295_old' + suffix +
            b' == p295_new' + suffix + b', "P295_DIFFERENT"); p295_old ')
    return before[:start]+expr+before[stop:]
