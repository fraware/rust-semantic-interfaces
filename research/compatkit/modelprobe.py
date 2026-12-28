"""Generate single-stub sensitivity checks for trusted, flat Rust fixtures."""
import argparse
from pathlib import Path
import re

NAME = r"[A-Za-z_][A-Za-z_0-9]*"


def instrument(source, harness):
    """Replace only the selected model body. Accept the P25 one-line subset."""
    if not re.fullmatch(NAME, harness):
        raise ValueError("invalid harness")
    pattern = (rf"(?m)^#\[kani::stub\(({NAME}), *({NAME})\)\]\n"
               rf"fn {harness}\(\) *\{{")
    hits = re.findall(pattern, source)
    if len(hits) != 1:
        raise ValueError("expected one simple stub attribute immediately above the harness")
    original, model = hits[0]
    if original == model or len(re.findall(rf"\bfn\s+{model}\b", source)) != 1:
        raise ValueError("ambiguous model")
    body = rf"(?m)^fn {model}\([^()\n]*\) *-> *[^{{}}\n]+\{{[^{{}}\n]*\}}$"
    match = re.search(body, source)
    if not match:
        raise ValueError("need a simple single-line model")
    marker = "P25_entered_" + model
    if marker in source:
        raise ValueError("marker already present")
    start = source.index("{",match.start())
    new = source[:start] + '{ panic!("'+marker+'") }' + source[match.end():]
    return new, original, model, marker


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("harness")
    parser.add_argument("destination",type=Path)
    args = parser.parse_args()
    body,_,_,marker = instrument(args.source.read_text(),args.harness)
    with args.destination.open("x") as f:
        f.write(body)
    print(marker)
