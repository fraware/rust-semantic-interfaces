"""Facilitator console. Run on a private host with extracted P12 evidence.

Show only the console to a consenting first-time participant. Each attempt
contains free text. Separate manual adjudication determines correctness.
"""
import argparse
import json
from pathlib import Path
import secrets
import time

LIMIT = 900
PROMPT = """Maintain support for Rust 1.86. CI denies warnings under 1.89 and 1.90.
Identify the failing location, explain the difference across releases and
propose a minimal patch that passes both jobs and preserves behavior.
Explain how you would validate it. Submit each attempt on one line.
Enter /stop to withdraw. Only answers within 15 minutes count."""


def packets(root):
    """Expose one case only. Exclude controls, follow-up builds and the solution."""
    source = (root / "work/exposed/src/lib.rs").read_text()
    cargo = (root / "work/exposed/Cargo.toml").read_text()
    native = [PROMPT, cargo, source]
    for version in ("1.89.0", "1.90.0"):
        events = [json.loads(line) for line in
                  (root / f"native-0-{version}-exposed.stdout").read_text().splitlines()]
        native.append("cargo +" + version + " clippy --all-targets -- -D warnings")
        for e in events:
            if e["reason"] == "compiler-message":
                native.append(e["message"]["rendered"] or e["message"]["message"])
            if e["reason"] == "build-finished":
                native.append("build success = " + str(e["success"]))
    rows = json.loads((root / "strict-audit.stdout").read_text())["clippy_findings"]
    report = json.loads((root / "strict/report.json").read_text())
    extra = []
    for arm in report["variants"]:
        case, = [c for c in arm["cases"] if c["case"] == "exposed"]
        row, = [r for r in rows if r["case"] == "exposed" and r["variant"] == arm["id"]]
        extra.append(json.dumps(dict(status=case["status"], **row), sort_keys=True))
    if len(extra) != 2:
        raise ValueError("incomplete trial packet")
    return {"native": "\n".join(native), "augmented": "\n".join(native + extra)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("evidence", type=Path)
    parser.add_argument("session", type=Path, help="new local file, anonymous ID only")
    args = parser.parse_args()
    material = packets(args.evidence)
    arm = secrets.choice(list(material))
    input("Confirm consent, first exposure and readiness. Press Enter to start.")
    with args.session.open("x", encoding="utf-8") as log:
        def save(**fields):
            print(json.dumps(fields), file=log, flush=True)

        save(arm=arm, limit_seconds=LIMIT, packet=material[arm])
        start = time.monotonic()
        print(material[arm], flush=True)
        while True:
            try:
                reply = input("Attempt or /stop > ").strip()
            except (EOFError, KeyboardInterrupt):
                reply = "/stop"
            elapsed = time.monotonic() - start
            if reply == "/stop":
                save(stop="withdrawn", seconds=elapsed)
                return
            if elapsed >= LIMIT:
                save(stop="timeout", seconds=LIMIT)
                return
            if reply:
                save(seconds=elapsed, attempt=reply)
                if input("Submit another attempt? [y/N] ").strip().lower() != "y":
                    save(stop="submitted", seconds=elapsed)
                    return


if __name__ == "__main__":
    main()
