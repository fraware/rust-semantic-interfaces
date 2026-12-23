"""Write a reviewable constrained Rust probe and source facts. Never run the target."""
import argparse
import json
from pathlib import Path

from constraints import generate
from derive import digest
from generate import functions
from refine import helpers
from symbolic import recover


def emit(raw, name):
    projected, recovered = recover(raw, name)
    node, = functions(projected)[name]
    local = helpers(node)
    meta, test = generate(projected, name)
    if local:
        marker = "    fn run"
        if test.count(marker)!=1:
            raise ValueError("ambiguous test template")
        test = test.replace(marker, "\n".join(local.values())+"\n"+marker, 1)
    meta.pop("original", None)
    meta.update(source_sha256=digest(raw), generated=digest(test.encode()),
                recovered=recovered, helpers={k:digest(v.encode()) for k,v in local.items()})
    return meta,test


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("harness")
    parser.add_argument("output",type=Path)
    args = parser.parse_args()
    try:
        meta,test = emit(args.source.read_bytes(), args.harness)
        args.output.mkdir(parents=True,exist_ok=False)
        (args.output/"challenge.rs").write_text(test,encoding="utf-8")
        (args.output/"facts.json").write_text(json.dumps(meta,indent=2)+"\n",encoding="utf-8")
    except (OSError,ValueError,KeyError) as exc:
        parser.error(str(exc))


if __name__=="__main__":
    main()
