"""Local facilitator timer for a first-exposure maintenance session.

Run in a separate terminal. Keep the clock running through all failed
attempts. An independent reviewer adjudicates the recorded decision later.
"""
import argparse
import json
import os
from pathlib import Path
import time

STAGES = ("setup", "register", "investigate", "false_alarm", "repair", "validate",
          "failed_attempt", "review")
OUTCOMES = ("preserve", "migrate", "no_change", "unresolved")


def record(stream, arm, case, limit, clock=time.monotonic, ask=input):
    start = clock()
    last, stage, attempts = 0.0, "setup", 0
    while True:
        def save(action, elapsed):
            stream.write(json.dumps(dict(arm=arm, case=case, stage=stage, action=action,
                                         elapsed=elapsed, duration=elapsed-last, budget=limit,
                                         failed_attempts=attempts))+"\n")
            stream.flush()
            os.fsync(stream.fileno())

        try:
            choice = ask(stage+" > ").strip()
        except (KeyboardInterrupt, EOFError):
            choice = "unresolved"
        elapsed = clock()-start
        if elapsed >= limit:
            save("timeout", limit)
            return
        if choice not in STAGES + OUTCOMES:
            print("Choose a stage or decision", *STAGES, *OUTCOMES)
            continue
        if choice == "failed_attempt":
            attempts += 1
        save(choice, elapsed)
        if choice in OUTCOMES:
            return
        last = elapsed
        if choice != "failed_attempt":
            stage = choice


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arm", choices=("native", "kit"))
    parser.add_argument("case", help="anonymous task identifier")
    parser.add_argument("log", type=Path)
    parser.add_argument("--seconds", type=int, default=1800)
    args = parser.parse_args()
    if args.seconds <= 0:
        parser.error("budget must be positive")
    print("Stages and decisions", *STAGES, *OUTCOMES)
    with args.log.open("x") as stream:
        record(stream, args.arm, args.case, args.seconds)


if __name__ == "__main__":
    main()
