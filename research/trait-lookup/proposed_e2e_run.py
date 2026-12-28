"""Run unchanged P2 proof corpus against the pinned Kani #5344 proposal.

This explicit adapter changes only the Git commit identity required by the
original P2 runner. Its fixture names, source blobs and acceptance logic are
loaded unchanged from the P2 code.
"""
from pathlib import Path
import sys
import e2e_run

BASE = "9bf41c80c4f6aa222b437f0bcf80d15c632b2867"
PROPOSED = "e5998cb6b4294dc57ae6c0f9fa95474832b7c632"


def main(args: list[str]) -> None:
    if len(args) != 3:
        raise SystemExit("usage: proposed_e2e_run.py KANI_DIR OUT_DIR original|public")
    if e2e_run.KANI_SHA != BASE:
        raise ValueError("the reused P2 source identity changed unexpectedly")
    e2e_run.KANI_SHA = PROPOSED
    e2e_run.run(Path(args[0]), Path(args[1]), args[2])


if __name__ == "__main__":
    main(sys.argv[1:])
