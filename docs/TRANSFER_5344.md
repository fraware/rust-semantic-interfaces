# Does the same edit survive the proposed Kani upgrade?

**19 December 2026 · Retrospective source replay · No builds or verifier executions**

The same textual migration produces the same file in either order. The original replication script rejects the proposed file because its identity has changed. Both observations are useful. A study that executed only the pinned script would record a failure even though the migration diff transfers exactly. Counting that failure as compiler breakage would overstate the cost.

## Evidence

The [earlier audit](UPGRADE_CASE_5344.md) holds the PR history and original classifier comparison. This replay pairs its exact [Kani base](https://github.com/model-checking/kani/commit/9bf41c80c4f6aa222b437f0bcf80d15c632b2867) and [proposed head](https://github.com/model-checking/kani/commit/e5998cb6b4294dc57ae6c0f9fa95474832b7c632) with the Rust sources for [November 23](https://github.com/rust-lang/rust/commit/137d1d49458b73b7b85d2c1599d8730886d65e47) and [December 18](https://github.com/rust-lang/rust/commit/78147363537551730187a46a130ed2bc2b08a8bd). Kani [job 154847192478](https://github.com/model-checking/kani/actions/runs/50208602235/job/154847192478) records the latter nightly as 1.102.0-nightly, short revision 781473635 at 02:20:42 UTC on December 18. The [Rust regression report](https://github.com/rust-lang/rust/issues/167796) independently identifies this nightly. The upstream job ran upstream code. Our earlier December 14 test pin differs.

The [input manifest](../evolution/transfer_5344_inputs.json) binds 19 upstream paths at specific revisions and two private files by Git blob. It includes the source used in the [demand assessment](INDEPENDENT_USE.md). The [replay](../evolution/transfer_5344.py) checks every identity before running the frozen migration with an empty test appendix in isolated temporary repositories. It checks the original guard on the proposed head separately. It applies the base migration diff to the proposed head and the upstream diff to the migrated base. The full files and the two migration diffs agree byte for byte. A three-way Git merge in both directions reproduced the same output. The two compiler patch targets match at both pins before and after applying the unchanged candidate.

| Comparison | Result |
|---|---|
| Migrated base file | `f9c78887cd322fe2bcb3b8c14940ab2b0206baf1` |
| Migrated proposal, both orders | `11a86dcad569be5db3ffca99aa7a02285a414f2b` |
| Direct extraction replacements in the upstream diff | 0 |
| Upstream replacements retained by the migrated file | 4 of 4 |
| Original migration script on proposed file | Expected version guard rejection |
| Provider patch targets | Both accepted the identical patch |
| Labor, soundness, behavioral equivalence and net cost | Unmeasured in this replay |

**Two of the four edits occur inside retained traversal.** [The visitor](https://github.com/model-checking/kani/blob/e5998cb6b4294dc57ae6c0f9fa95474832b7c632/kani-compiler/src/kani_middle/codegen_units.rs#L622-L637) changes how it reads function-item types and closure or coroutine types. The other edits move an import and adjust reference peeling in nondeterministic model selection. These are observed replacements, not a lower bound on necessary repairs.

The compiler also adapts. [The December bridge](https://github.com/rust-lang/rust/blob/78147363537551730187a46a130ed2bc2b08a8bd/compiler/rustc_public_bridge/src/context/impls.rs#L595-L599) returns the type kind by value. Its vtable operation also changes. Public MIR conversion adds storage handling and [an unimplemented projection case](https://github.com/rust-lang/rust/blob/78147363537551730187a46a130ed2bc2b08a8bd/compiler/rustc_public/src/unstable/convert/stable/mir.rs#L465-L476). These surrounding changes defeat any inference from two unchanged target files to general provider compatibility. No evidence here shows that the accessor reaches that projection case. No extra contract maintenance is attributed to these changes.

## Reproduction

Python 3.11+ and Git on Linux. Executed locally with Python 3.12.16 and Git 2.56.1. From the private project root, set KANI and RUST to existing Git repositories containing the exact commits. The snippet reads Git objects directly. It never checks out or executes upstream code.

```bash
set -eu
export SNAPSHOTS="$(mktemp -d)"
export KANI RUST
python3 - <<'PY'
import json, os, pathlib, subprocess
from evolution.transfer_5344 import KANI, RUST
for name in json.loads(pathlib.Path("evolution/transfer_5344_inputs.json").read_text()):
    rev, path = name.split("/", 1)
    if rev in {"integration", "review"}:
        continue
    repo = {**dict.fromkeys(KANI, "KANI"), **dict.fromkeys(RUST, "RUST")}[rev]
    target = pathlib.Path(os.environ["SNAPSHOTS"], name)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(subprocess.check_output(
        ["git", "--no-replace-objects", "-C", os.environ[repo], "show", f"{rev}:{path}"]))
PY
python3 -m unittest discover -s evolution -p test_transfer_and_screen.py -v
python3 evolution/transfer_5344.py "$SNAPSHOTS" > "$SNAPSHOTS/report.json"
diff -u evolution/transfer_5344_result.json "$SNAPSHOTS/report.json"
```

Local run used GitHub content fetched by immutable revision and matched each blob in the manifest. The clone-based extraction snippet is an alternative input route. A separate local check changed one byte sequence by appending a space to the proposed source and confirmed rejection. A synthetic history containing the exact two toolchain blobs selected their transition. This fixture is excluded from prospective evidence. [Machine output](../evolution/transfer_5344_result.json) records the exact provider outputs and migration digest. The method tests one file and two compiler patch targets. It excludes the test appendix, the other 31 Kani paths, builds, dependencies, execution, performance and human work. This selected case stays retrospective even if the PR lands. See [prospective selection](NEXT_TRANSITION.md).
