"""Recheck pinned source locations and run original shape reductions only."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import tempfile
from urllib.request import urlopen

from effects import measure

SITES = json.loads(Path(__file__).with_name("sites.json").read_text())


def check_site(site, source):
    """Validate the selected spelling. Context labels come from manual review."""
    lines = source.splitlines()
    chunk = "".join(lines[site["line"] - 1:site["line"] + 3])
    if not re.search(r"\brepeat\(" + site["kind"] + r"::.*?\)\s*\.take\(", chunk):
        raise ValueError(f"source mismatch: {site['url']}")
    return sorted(set(re.findall(r"\b(?:Arc|Rc)::(?:try_unwrap|strong_count|get_mut)\b", source)))


def probe(context, kind):
    prefix = "use std::" + {"Rc": "rc", "Arc": "sync"}[kind] + "::" + kind + ";\n"
    if context == "concrete":
        return prefix + """
        struct Slots(std::iter::Take<std::iter::Repeat<Arc<i32>>>);
        let mut slots = Slots(std::iter::repeat(Arc::new(1)).take(1));
        let item = slots.0.next().unwrap();
        (*item, Arc::strong_count(&item) as i32)""", 1, 2
    if context == "external":
        return prefix + """
        let keep = Arc::new(1);
        let mut counts = 0;
        for item in std::iter::repeat(Arc::clone(&keep)).take(3) {
            counts += i32::from(Arc::try_unwrap(item).is_ok());
        }
        (*keep, counts)""", 1, 0
    if context != "collect":
        raise ValueError(context)
    return prefix + f"""
        let items: Vec<_> = std::iter::repeat({kind}::new(1)).take(3).collect();
        (items.len() as i32, {kind}::strong_count(&items[0]) as i32)""", 3, 3


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", action="store_true", help="read pinned files without executing them")
    args = parser.parse_args()
    for site in SITES:
        if args.sources:
            url = site["url"]
            if not re.fullmatch(r"https://github.com/[\w.-]+/[\w.-]+/blob/[0-9a-f]{40}/[\w./-]+", url):
                raise ValueError("unrecognized pin")
            url = url.replace("github.com", "raw.githubusercontent.com").replace("/blob/", "/")
            with urlopen(url, timeout=30) as response:
                raw = response.read(2_000_000)
                if hashlib.sha256(raw).hexdigest() != site["sha256"]:
                    raise ValueError(f"source digest mismatch: {url}")
                matches = check_site(site, raw.decode())
            print("SITE", site["url"], matches, flush=True)
    for context, kind in sorted({(s["context"], s["kind"]) for s in SITES}):
        with tempfile.TemporaryDirectory() as work:
            row = measure(Path(work), "1.101.0", "manual_repeat_n", probe(context, kind))
            print("SHAPE", context, kind, json.dumps(row), flush=True)
            if context == "concrete":
                if row["status"] != "compile_failure" or set(row["errors"]) != {"mismatched types"}:
                    raise RuntimeError("concrete iterator type result changed")
            elif row["status"] != "same":
                raise RuntimeError("inspect downstream reduction")


if __name__ == "__main__":
    main()
