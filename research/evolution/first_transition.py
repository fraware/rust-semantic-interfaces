"""Screen a local Kani main history up to a recorded immutable tip, oldest first."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import tomllib

ANCHOR = "9bf41c80c4f6aa222b437f0bcf80d15c632b2867"
BASE_BLOB = "864a9691aa2c3f1a51f652bc52c388cdad51edb6"
PATH = "rust-toolchain.toml"


def git(repo, *args):
    return subprocess.check_output(["git", "--no-replace-objects", "-C", str(repo), *args])


def channel(data):
    """Treat loss of the pin as an interruption, never a negative observation."""
    cfg = tomllib.loads(data.decode("utf-8"))
    table = cfg.get("toolchain")
    value = table.get("channel") if isinstance(table, dict) else None
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError("unusable toolchain channel")
    return value


def inspect_pin(repo, commit):
    entry = git(repo, "ls-tree", commit, "--", PATH).decode().split()
    if len(entry) != 4 or entry[0] not in {"100644", "100755"} or entry[1] != "blob":
        raise ValueError(f"{commit}: missing or non-regular {PATH}")
    return {"commit": commit, "blob": entry[2],
            "channel": channel(git(repo, "cat-file", "blob", entry[2]))}


def screen(repo: Path, tip: str, *, anchor=ANCHOR, baseline=BASE_BLOB):
    """Include every first-parent commit through the first different channel.

    Testing overrides are unavailable from the command line. The caller records
    the provenance of the upstream main tip separately.
    """
    for oid in (anchor, tip):
        if not re.fullmatch("[0-9a-f]{40}", oid) or git(repo, "cat-file", "-t", oid) != b"commit\n":
            raise ValueError("full Git commit identity required")
    if git(repo, "rev-parse", "--is-shallow-repository").strip() != b"false":
        raise ValueError("shallow repository")
    rows = git(repo, "rev-list", "--first-parent", "--reverse", "--parents",
               f"{anchor}..{tip}").decode().splitlines()
    prev = anchor
    for row in rows:
        parts = row.split()
        if len(parts) < 2 or parts[1] != prev:
            raise ValueError("anchor is outside the first-parent chain")
        prev = parts[0]
    if prev != tip:
        raise ValueError("incomplete or reversed interval")
    start = inspect_pin(repo, anchor)
    if start["blob"] != baseline:
        raise ValueError("baseline changed")
    result = {"anchor": start, "tip": tip, "ledger": [], "selected": None}
    prev = anchor
    for row in rows:
        commit = row.split()[0]
        record = inspect_pin(repo, commit)
        changed = record["channel"] != start["channel"]
        record["reason"] = "channel changed" if changed else "same channel"
        record["parent"] = prev
        result["ledger"].append(record)
        if changed:
            result["selected"] = [prev, commit]
            break
        prev = commit
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("repo", type=Path)
    cli.add_argument("tip", help="full observed Kani main commit SHA")
    args = cli.parse_args()
    print(json.dumps(screen(args.repo, args.tip), indent=2, sort_keys=True))
