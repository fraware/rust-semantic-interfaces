"""Shadow every decision with a real execution. Use only on the pinned fixture."""
import json
import tempfile
from pathlib import Path
from deps import analyze, digest
from history import OUT, call, checkout, edit

PROBE = b"""
#[test]
fn dependency_control() {
    let extra = sex_index_of_form_type(NPC_FORM_TYPE, 1);
    println!("\\nEXTRA {}", extra);
    let branch = sex_index(true, 1);
    let amount = npc_scale(None, 0, None);
    if branch == SEX_INDEX_FEMALE {
        assert_eq!(amount, 1.0);
    } else {
        assert_eq!(amount, 1.0);
    }
}
"""
MODES = ("base", "regroup", "neutral", "flag", "default", "unrelated")
BUILD = ("rustc", "--edition=2024", "--test", "-Cstrip=symbols", "scale.rs", "-o", "unit")


def instrument(data, graph):
    for key, site in reversed(list(graph["sites"].items())):
        if not site["native"]:
            continue
        a, b = site["start"], site["end"]
        code = (b"{ let ok = std::panic::catch_unwind(|| { " + data[a:b] +
                b'; }).is_ok(); println!("\\nSITE ' + key.encode() + b' {}", ok); }')
        data = data[:a] + code + data[b:]
    return data


def single(data, tests, target):
    for key, node in reversed(list(tests.items())):
        if key == target:
            continue
        attr = node.prev_named_sibling
        if attr.text != b"#[test]":
            raise ValueError("unexpected test attribute")
        data = data[:attr.start_byte] + b"#[cfg(any())]" + data[attr.end_byte:]
    return data


def trial(root, tag, data, *args):
    (root/"scale.rs").write_bytes(data)
    call(root, tag+"-build", *BUILD)
    binary = digest((root/"unit").read_bytes())
    call(root, tag, "./unit", *args, required=False)
    return binary


def run(root):
    versions = checkout(root)
    call(root, "compiler", "rustc", "-vV")
    records = {}
    for label, files in versions.items():
        for module in ("scale", "placement"):
            data = files[module+".rs"].encode()
            graph, tests = analyze(data)
            binaries = {}
            for key, node in tests.items():
                tag = label+"-"+key
                # Both standalone modules use the same fixed input filename.
                binary = trial(root, tag, single(data, tests, key), "--exact", "tests::"+key)
                binaries[key] = dict(binary=binary, source=digest(node.text))
            records[label+"-"+module] = dict(graph=graph, units=binaries)
    for mode in MODES:
        data = edit(versions["after"]["scale.rs"], mode).encode() + PROBE
        graph, _ = analyze(data)
        records[mode] = dict(graph=graph)
        trial(root, mode+"-plain", data, "--test-threads=1")
        trial(root, mode+"-trace", instrument(data, graph), "--test-threads=1", "--nocapture")
    (OUT/"impact.json").write_text(json.dumps(records, sort_keys=True, indent=2))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        run(Path(tmp))
