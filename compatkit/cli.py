"""Command-line entrypoint for the private Rust Semantic Compatibility Kit."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from .runner import run
from .schema import ContractError, read_plan


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="rust-semantic-compat",
        description="Check task-relative Rust semantic decisions across toolchains.",
    )
    commands = parser.add_subparsers(dest="action", required=True)
    check = commands.add_parser("check", help="execute a strict v1 compatibility manifest")
    check.add_argument("manifest", type=Path)
    check.add_argument("--out", type=Path, required=True,
                       help="new directory for machine/human reports and original raw logs")
    args = parser.parse_args(argv)
    try:
        plan = read_plan(args.manifest)
        report = run(plan, args.out)
    except (ContractError, OSError, ValueError) as exc:
        print(f"compatibility kit: {exc}", file=sys.stderr)
        return 2
    print(f"Compatibility {report['status']}: {args.out / 'report.md'}")
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
