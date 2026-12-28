"""Development-only helper relocation and fixed-budget byte sampling."""
import re
from generate import attributes


def helpers(node):
    """Retain directly referenced sibling helpers, including calls inside macros.

    Relocation is a test projection. Quarantine hidden draws and attributed
    helpers rather than interpreting their verification semantics.
    """
    siblings = {}
    for item in node.parent.named_children:
        if item.type == "function_item" and item != node:
            name = item.child_by_field_name("name").text
            siblings.setdefault(name, []).append(item)
    pending = [node.text]
    chosen = {}
    while pending:
        text = pending.pop()
        for name, items in siblings.items():
            if name in chosen or not re.search(rb"(?<![\w.:])"+re.escape(name)+rb"\s*\(", text):
                continue
            if len(items) != 1:
                raise ValueError("ambiguous sibling helper")
            item = items[0]
            if any(a.startswith("#[") for a in attributes(item)) or re.search(
                    rb"\bkani\s*::|\bunsafe\b|\bp28_", item.text):
                raise ValueError("nonordinary sibling helper: "+name.decode())
            chosen[name] = item.text
            pending.append(item.text)
    return {k.decode(): v.decode() for k,v in chosen.items()}


def guided(raw, inputs, program, budget):
    """Spend exactly the baseline trial count, including duplicates."""
    scalar = inputs == ["u8"]
    if not scalar and (len(inputs) != 1 or not re.fullmatch(r"\[u8;\d+\]", inputs[0])):
        return None
    # Source tokens serve as hints only, including matches in comments.
    literals = list(dict.fromkeys(re.findall(rb"b'([ -~])'", raw)))[:32]
    seeds = list(dict.fromkeys([ord("A"), ord("0"), ord("a"), 0, 255] +
                               [x[0] for x in literals]))
    if scalar:
        marker = "for p28_arg0 in "
        replacement = "for value in "+str(seeds)+" {probe!(value);} "
    else:
        n = int(inputs[0][4:-1])
        marker = f"visit!({n});"
        replacement = """
        for value in SEEDS { probe!([value;SIZE]); }
        for pos in 0..SIZE {
            for fill in [65u8,48,97,0,255] {
                for byte in SEEDS {
                    let mut sample = [fill;SIZE];
                    sample[pos] = byte;
                    probe!(sample);
                }
            }
        }
        """.replace("SIZE",str(n)).replace("SEEDS",str(seeds))
    if (program.count(marker) != 1 or program.count("count += 1;") != 1
            or program.count("P28 stopped on panic") != 1):
        raise ValueError("unexpected sampling template")
    # Keep the original schedule as a fallback for any unspent trials.
    program = program.replace(marker, replacement+marker, 1)
    program = program.replace("let mut active = 0usize;",
                              "if count < "+str(budget)+" { let mut active = 0usize;", 1)
    return program.replace('panic!("P28 stopped on panic");', 'panic!("P28 stopped on panic"); }', 1)
