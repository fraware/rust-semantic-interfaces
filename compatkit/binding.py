"""Emit an ordinary Rust unit test from a scalar contract. Never run the source."""
import json
import math
from pathlib import Path
import re

from .observations import require


def literal(value):
    """Only emit scalar literals and Option values. Rust checks the actual types."""
    if type(value) is bool:
        return "true" if value else "false"
    if type(value) is int and -(2**127) <= value < 2**128:
        return str(value)
    if isinstance(value, dict) and set(value) == {"f64"}:
        number = value["f64"]
        require(type(number) in (float, int) and
                (type(number) is float or abs(number) <= 2**53) and math.isfinite(number),
                "expected a finite binary64 value")
        return repr(float(number)) + "f64"
    if value is None:
        return "None"
    if isinstance(value, dict) and set(value) == {"some"} and type(value["some"]) in (int, bool):
        return "Some(" + literal(value["some"]) + ")"
    raise ValueError("expected integer, Boolean, tagged f64, null or a scalar some value")


def unique_keys(items):
    result = dict(items)
    require(len(items) == len(result), "duplicate contract key")
    return result


def generate(source, spec):
    """Use one unqualified module-local function. Refuse ambiguous declarations."""
    require(isinstance(spec, dict) and set(spec) == {"function", "cases"}, "invalid contract keys")
    name = spec["function"]
    require(isinstance(name, str) and re.fullmatch(r"[a-zA-Z_]\w*", name, re.ASCII), "invalid function")
    declarations = re.findall(r"\bfn\s+" + name + r"\b", source)
    require(len(declarations) == 1, "expected one function declaration in this source file")
    require("compatkit_contract" not in source, "test name already present")
    cases = spec["cases"]
    require(isinstance(cases, list) and 1 <= len(cases) <= 256, "expected 1 to 256 cases")
    seen = set()
    lines = ["", "#[test]", "fn compatkit_contract() {"]
    arity = None
    for case in cases:
        require(isinstance(case, list) and len(case) == 2, "expected [arguments, expected]")
        args, expected = case
        require(isinstance(args, list) and len(args) <= 16, "invalid arguments")
        if arity is None:
            arity = len(args)
        require(len(args) == arity, "inconsistent argument count")
        call = name + "(" + ", ".join(map(literal, args)) + ")"
        require(call not in seen, "duplicate input")
        seen.add(call)
        if expected == "panic":
            lines.append(f"    assert!(std::panic::catch_unwind(|| {call}).is_err());")
        else:
            lines.append(f"    assert_eq!({call}, {literal(expected)});")
    return "\n".join(lines + ["}", ""])


def bind(source: Path, contract: Path, out: Path):
    spec = json.loads(contract.read_bytes(), object_pairs_hook=unique_keys)
    test = generate(source.read_text(), spec)
    with out.open("x", encoding="utf-8") as handle:
        handle.write(test)
    print(json.dumps({"function": spec["function"], "cases": len(spec["cases"]), "test": str(out)}))
    return 0
