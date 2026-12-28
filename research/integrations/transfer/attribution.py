"""Post-hoc P14 attribution. Replay archived commands up to the first missing step.

The optional transformations alter only diagnostic representations in memory.
No builds or repairs are credited from this analysis. Run against P13.
"""
from pathlib import Path
import hashlib
import json
import sys
import tempfile
from unittest.mock import patch

from compatkit import diagnose


class Boundary(Exception):
    """Stop when the original run has no evidence for a new command."""


def check(ok, why):
    if not ok:
        raise ValueError(why)


def transform(raw, name, original, automatic, mode):
    """Change one representation only, never the source effect of the suggestion."""
    if (name, mode) not in {("original-after", "join"), ("suggestion-floor", "omit")}:
        return raw
    output = []
    for line in raw.splitlines(keepends=True):
        event = json.loads(line)
        msg = event.get("message", {})
        if msg.get("level") == "error":
            if mode == "omit":
                if (msg["code"] is None and not msg["spans"]
                        and msg["message"] == "aborting due to previous error"):
                    continue
            else:
                edits, = [[s for s in child["spans"] if s.get("suggested_replacement") is not None]
                          for child in msg["children"]
                          if any(s.get("suggested_replacement") is not None for s in child["spans"])]
                if len(edits) == 1:
                    output.append(line)
                    continue
                edits.sort(key=lambda s: s["byte_start"])
                check(len(edits) == 2 and edits[0]["byte_end"] <= edits[1]["byte_start"], "overlap")
                check(all(s["file_name"] == "src/lib.rs" and not s["expansion"]
                          and s["suggestion_applicability"] == "MachineApplicable" for s in edits),
                      "not direct source edits")
                left, right = edits
                joined = (left["suggested_replacement"]
                          + original[left["byte_end"]:right["byte_start"]].decode()
                          + right["suggested_replacement"])
                equivalent = original[:left["byte_start"]] + joined.encode() + original[right["byte_end"]:]
                check(equivalent == automatic, "edit differs from actual native fix")
                span = dict(left, byte_end=right["byte_end"], column_end=right["column_end"],
                            suggested_replacement=joined)
                msg["children"] = [{"spans": [span]}]
                line = json.dumps(event).encode() + b"\n"
        output.append(line)
    return b"".join(output)


def replay(row, mode):
    data = json.loads((row / "kit/diagnosis.json").read_text())
    original = (row / "input/src/lib.rs").read_bytes()
    automatic = (row / "automatic.rs").read_bytes()

    def archived(argv, *, cwd, env, output, timeout):
        name = output.name
        if name.startswith("suggestion-"):
            check((cwd / "src/lib.rs").read_bytes() == automatic, "unexpected Rust edit")
        if name not in data["commands"]:
            raise Boundary(name)
        entry = data["commands"][name]
        check(entry["toolchain"] == env["RUSTUP_TOOLCHAIN"], "wrong toolchain")
        check([Path(x).name for x in argv] == [Path(x).name for x in entry["argv"]], "wrong argv")
        raw = (row / "kit" / entry["stdout"]).read_bytes()
        check(hashlib.sha256(raw).hexdigest() == entry["stdout_sha256"], "digest mismatch")
        output.parent.mkdir(parents=True, exist_ok=True)
        changed = transform(raw, name, original, automatic, mode)
        output.write_bytes(changed)
        return dict(entry, stdout=str(output), stdout_bytes=len(changed))

    with tempfile.TemporaryDirectory() as tmp, patch.object(diagnose, "_execute", archived):
        try:
            diagnose.diagnose_crate(row / "input/Cargo.toml", data["floor"], data["before"],
                                    data["after"], Path(tmp) / "out")
        except Boundary as exc:
            return "next command " + str(exc)
        except ValueError as exc:
            return "stopped " + str(exc)
    raise RuntimeError("expected a refusal or a missing command")


def main(root):
    primary = sorted(root.glob("primary-*"))
    check(len(primary) == 4, "incomplete primary corpus")
    for row in primary:
        result = {mode: replay(row, mode) for mode in ("original", "omit", "join")}
        check(result["original"] == "stopped " + (row / "kit.stderr").read_text().strip()
              .removeprefix("diagnosis incomplete: "), "failure did not reproduce")
        check(sorted([result["omit"], result["join"]]) in
              (sorted([result["original"], "next command policy-floor"]),
               sorted([result["original"], "next command registry-1.72.0"])), result)
        print(row.name, json.dumps(result))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
