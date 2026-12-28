"""Verify the union of original source trees and relative documentation links."""
import json
from pathlib import Path
import re
import subprocess

root=Path(__file__).resolve().parents[1]
inv=json.loads((root/"docs/source-inventory.json").read_text())
index={}
for line in subprocess.check_output(["git","ls-files","-s"],cwd=root,text=True).splitlines():
    metadata,path=line.split("\t",1)
    mode,sha,stage=metadata.split()
    if stage!="0":
        raise ValueError(f"unmerged path: {path}")
    index[path]=(mode,sha)
count=0
for path,item in inv["files"].items():
    if path in inv["overridden"]:
        continue
    actual=subprocess.check_output(["git","hash-object",path],cwd=root,text=True).strip()
    if index[path]!=(item["mode"],item["blob"]) or actual!=item["blob"]:
        raise ValueError(f"source mismatch: {path}")
    count+=1
links=0
for path in [root/"README.md",*sorted((root/"docs").glob("*.md")),root/"evidence/README.md"]:
    for link in re.findall(r"\]\(([^)]+)\)",path.read_text()):
        if link.startswith(("https://","http://","#")):
            continue
        dest=(path.parent/link.split("#")[0]).resolve()
        if not dest.is_relative_to(root) or not dest.exists():
            raise ValueError(f"broken relative link in {path.name}: {link}")
        links+=1
print(json.dumps({"source_files_verified":count,"intentional_overrides":inv["overridden"],"relative_links_verified":links},indent=2))
