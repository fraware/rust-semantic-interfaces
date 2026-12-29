"""Command-line entrypoint for the Rust Semantic Compatibility Kit."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .audit import EvidenceError, verify_evidence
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
    verify = commands.add_parser(
        "verify", help="independently reparse an existing report's original logs"
    )
    verify.add_argument("report_dir", type=Path)
    compare = commands.add_parser(
        "compare", help="experimental: check one standalone Rust library on two toolchains"
    )
    compare.add_argument("source", type=Path)
    compare.add_argument("--before", required=True)
    compare.add_argument("--after", required=True)
    compare.add_argument("--edition", choices=["2015", "2018", "2021", "2024"], default="2021")
    compare.add_argument("--out", type=Path, required=True, help="new directory for inputs and report")
    workspace = commands.add_parser("workspace", help="experimental: check all locked Cargo workspace targets")
    workspace.add_argument("manifest", type=Path)
    workspace.add_argument("--before", required=True)
    workspace.add_argument("--after", required=True)
    workspace.add_argument("--lint", help="also check a named Clippy lint, e.g. clippy::needless_return")
    workspace.add_argument("--out", type=Path, required=True, help="new directory outside the workspace")
    diagnose = commands.add_parser("diagnose", help="experimental: test a new Clippy finding against a Rust floor")
    diagnose.add_argument("manifest", type=Path, help="trusted standalone Cargo.toml")
    for option in ("floor", "before", "after"):
        diagnose.add_argument("--" + option, required=True, help="installed stable release X.Y.Z")
    diagnose.add_argument("--out", type=Path, required=True, help="new directory outside the crate")
    fix = commands.add_parser("check-fix", help="experimental: compare tests before and after Cargo Clippy --fix")
    fix.add_argument("manifest", type=Path)
    fix.add_argument("--toolchain", required=True)
    fix.add_argument("--lint", required=True)
    fix.add_argument("--out", type=Path, required=True)
    scan = commands.add_parser("review-edits", help="experimental: inspect existing Cargo JSON offline")
    scan.add_argument("stream", type=Path)
    scan.add_argument("--out", type=Path, required=True)
    pair = commands.add_parser("compare-edits", help="experimental: compare original edited edited original outputs")
    pair.add_argument("report", type=Path)
    pair.add_argument("site")
    pair.add_argument("streams", type=Path, nargs=4)
    binding = commands.add_parser("bind-tests", help="experimental: emit a Rust unit test from a scalar contract")
    binding.add_argument("source", type=Path)
    binding.add_argument("contract", type=Path)
    binding.add_argument("--out", type=Path, required=True)
    dispatch = commands.add_parser("resolve", help="experimental: compare a registered Rust method call")
    dispatch.add_argument("source", type=Path)
    for option in ("before", "after", "trait", "expect"):
        dispatch.add_argument("--" + option, required=True)
    dispatch.add_argument("--out", type=Path, required=True)
    discovery = commands.add_parser("discover", help="experimental: minimize finite observation contracts")
    discovery.add_argument("rows", type=Path)
    refine = commands.add_parser("refine", help="experimental: refine integer linear contracts")
    refine.add_argument("model", type=Path)
    refine.add_argument("--lean", type=Path, help="write a new Lean proof source file")
    args = parser.parse_args(argv)
    if args.action == "refine":
        from .refine import run as refine_model
        try:
            return refine_model(args.model, args.lean)
        except (OSError, ValueError, RecursionError) as exc:
            print(f"refinement incomplete: {exc}", file=sys.stderr)
            return 2
    if args.action == "discover":
        from .contracts import read_contracts
        try:
            result = read_contracts(args.rows)
            print(result)
            return int(json.loads(result)["status"] == "insufficient")
        except (OSError, ValueError, RecursionError) as exc:
            print(f"discovery incomplete: {exc}", file=sys.stderr)
            return 2
    if args.action == "resolve":
        from .resolution import resolve
        try:
            return resolve(args.source, args.before, args.after, args.trait, args.expect, args.out)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            print(f"resolution incomplete: {exc}", file=sys.stderr)
            return 2
    if args.action == "bind-tests":
        from .binding import bind
        try:
            return bind(args.source, args.contract, args.out)
        except (OSError, ValueError, RecursionError) as exc:
            print(f"binding incomplete: {exc}", file=sys.stderr)
            return 2
    if args.action in ("review-edits", "compare-edits"):
        from .observations import compare, scan as review
        try:
            if args.action == "review-edits":
                return review(args.stream, args.out)
            return compare(args.report, args.site, args.streams)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            print(f"review incomplete: {exc}", file=sys.stderr)
            return 2
    if args.action == "check-fix":
        from .behavior import check_fix
        try:
            return check_fix(args.manifest, args.toolchain, args.lint, args.out)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            print(f"comparison incomplete: {exc}", file=sys.stderr)
            return 2
    if args.action == "diagnose":
        from .diagnose import diagnose_crate
        try:
            return diagnose_crate(args.manifest, args.floor, args.before, args.after, args.out)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            print(f"diagnosis incomplete: {exc}", file=sys.stderr)
            return 2
    if args.action == "verify":
        try:
            result = verify_evidence(args.report_dir)
        except (ContractError, EvidenceError, OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError) as exc:
            print(f"compatibility kit: evidence rejected: {exc}", file=sys.stderr)
            return 1
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    try:
        if args.action == "workspace":
            from .workspace import prepare
            args.manifest = prepare(args.manifest, args.before, args.after, args.lint, args.out)
            args.out = args.out / "report"
        elif args.action == "compare":
            from .compiler import prepare
            args.manifest = prepare(args.source, args.before, args.after, args.edition, args.out)
            args.out = args.out / "report"
        plan = read_plan(args.manifest)
        report = run(plan, args.out)
    except (ContractError, OSError, ValueError) as exc:
        print(f"compatibility kit: {exc}", file=sys.stderr)
        return 2
    print(f"Compatibility {report['status']}: {args.out / 'report.md'}")
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
