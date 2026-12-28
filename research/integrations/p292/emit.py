"""Emit an inspectable structured probe without modifying the input crate."""
import argparse
import json
from pathlib import Path

from derive import digest
from domains import emit_structured


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("harness")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        raw = args.source.read_bytes()
        meta, test = emit_structured(raw, args.harness)
        meta.pop("original")  # The intermediate seed harness is not the source.
        meta["source_sha256"] = digest(raw)
        args.output.mkdir(parents=True, exist_ok=False)
        (args.output/"challenge.rs").write_text(test, encoding="utf-8")
        (args.output/"domain.json").write_text(json.dumps(meta, indent=2)+"\n")
    except (ValueError, KeyError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
