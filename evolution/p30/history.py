"""Cross-check frozen selector against a backwards walk of raw commit objects."""
import json
import subprocess
import sys
import tomllib
from pathlib import Path

root = Path("results")
selection = json.loads((root/"selector.json").read_text())
tip = sys.argv[2]
anchor = "9bf41c80c4f6aa222b437f0bcf80d15c632b2867"
def git(*args):
    return subprocess.check_output(["git", "-C", sys.argv[1], *args])

rows = []
oid = tip
while True:
    header = git("cat-file","commit",oid).split(b"\n\n",1)[0].decode()
    parents = [l[7:] for l in header.splitlines() if l.startswith("parent ")]
    def blob(path):
        return git("rev-parse",oid+":"+path).decode().strip()
    path = "rust-toolchain.toml"
    content = git("show",oid+":"+path)
    rows.append(dict(commit=oid, parents=parents, tree=header.splitlines()[0][5:],
                     channel=tomllib.loads(content.decode())["toolchain"]["channel"],
                     blob=blob(path), classifier=blob("kani-compiler/src/kani_middle/codegen_units.rs"),
                     lock=blob("Cargo.lock")))
    if oid == anchor:
        break
    oid = parents[0]
rows.reverse()
(root/"history.json").write_text(json.dumps(rows,indent=2))
if selection["tip"]!=tip or selection["anchor"]!={k:rows[0][k] for k in ("commit","blob","channel")}:
    sys.exit("anchor or tip mismatch")
ledger = []
for prev,row in zip(rows,rows[1:]):
    change = row["channel"]!=prev["channel"]
    ledger.append(dict(commit=row["commit"],blob=row["blob"],channel=row["channel"],
                       parent=prev["commit"],reason="channel changed" if change else "same channel"))
    if change:
        if selection["ledger"]!=ledger or selection["selected"]!=[prev["commit"],row["commit"]]:
            sys.exit("selection mismatch")
        break
else:
    sys.exit("expected a registered event")
for a,b in zip(rows,rows[1:]):
    if a["channel"]!=b["channel"]:
        print(a["commit"],b["commit"],b["channel"])
