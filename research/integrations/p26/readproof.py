"""Read one archived proof. Use the original source or a generated inventory."""
import argparse
import json
from pathlib import Path
import sys

from graph import graph


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--harness", required=True, help="Unique, unqualified harness name")
    parser.add_argument("--log", type=Path, required=True)
    parser.add_argument("--metadata", type=Path, action="append", required=True)
    parser.add_argument("--exit-code", type=int, required=True)
    sources = parser.add_mutually_exclusive_group(required=True)
    sources.add_argument("--inventory", type=Path)
    sources.add_argument("--source", type=Path, help="Original Rust harness file, requires Tree-sitter")
    args = parser.parse_args()
    try:
        if args.source:
            from generate import inventory
            specs = inventory(args.source.read_bytes())
        else:
            specs = json.loads(args.inventory.read_bytes())
        docs = [json.loads(p.read_bytes()) for p in args.metadata]
        result = graph(args.log.read_text(encoding="utf-8"),args.exit_code,args.harness,
                       docs,specs[args.harness])
        print(json.dumps(result,indent=2))
        return 0 if result["status"]=="verified" else 1
    except (ImportError, OSError, KeyError, TypeError, ValueError, AttributeError) as error:
        print(f"Cannot establish proof dependencies: {error}",file=sys.stderr)
        return 2


if __name__=="__main__":
    sys.exit(main())
