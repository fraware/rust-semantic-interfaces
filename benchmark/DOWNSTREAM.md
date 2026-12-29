# When the suggested iterator has the wrong type

**A machine-applicable edit fails on an isolated real module.** The
[Holaplex dependency iterator](https://github.com/holaplex/hub-cli/blob/babcbf955020e200af6c03f8a9766f06d8eed427/src/common/toposort.rs#L67)
stores a concrete `Take<Repeat<Arc<_>>>`. The suggested expression has
type `RepeatN<Arc<_>>`. Matching item types do not make those iterator
types interchangeable.

[Replay](module_replay.py) downloads the unchanged module and its original
Cargo.lock at a pinned revision, checks both digests, and compiles the module
as the root of a temporary library. The manifest uses edition 2021, dispose
0.5.0 and parking_lot 0.12.1. All 28 resolved registry packages match
versions, sources and checksums from the original lock. No upstream
source is redistributed. The complete application is outside this test.

| Rust | Original check | Default lint | Apply exact suggestion | Cargo clippy --fix |
| --- | --- | --- | --- | --- |
| 1.85.0 | Pass | Absent | No edit | Not attempted |
| 1.86.0 | Pass | MachineApplicable | E0308 | Exit 0, unchanged, passes |
| 1.101.0 | Pass | MachineApplicable | E0308 | Exit 0, unchanged, passes |

The two edited modules have the same digest. Cargo left the source intact in
both native trials. A tool applying the diagnostic directly would encounter a
type error. This is separate from the [silent ownership change](RESOURCES.md).
There is no evidence here of a failed deployment or broken upstream checkout.
See [recorded outcomes](module-baseline.json).

## Selection and limits

On 29 December 2026 we searched public Rust source for repeat expressions
containing Arc or Rc together with take, try_unwrap or strong_count. We
manually reviewed five distinct pinned sites. This is a purposive sample.
[sites.json](sites.json) captures file versions, hashes, line numbers and
context labels. The other four projects received source review and original
reduced tests. Only Holaplex received direct module compilation.

| Site | Context | Reduced observation on 1.101.0 |
| --- | --- | --- |
| [Xline](https://github.com/xline-kv/Xline/blob/71479a4fabdd12fe67eec0bee95e652976937541/crates/curp/src/server/raw_curp/log.rs#L702) | Retained Arc in a test | Unwrap still blocked |
| [Holaplex](https://github.com/holaplex/hub-cli/blob/babcbf955020e200af6c03f8a9766f06d8eed427/src/common/toposort.rs#L67) | Concrete iterator storage | Type mismatch |
| [InfluxDB IOx](https://github.com/metrico/influxdb_iox/blob/ab17bbc9efbb8568ea5a95ccb9d4bbddd33fc9ea/iox_query/src/physical_optimizer/sort/push_sort_through_union.rs#L654) | Collected Arc handles | Final count preserved |
| [Thiscord](https://github.com/BugraEryilmaz/thiscord_bk/blob/995ac73ec1b6ea8f8ec29014d2c4b6fa80026333/frontend/src-tauri/src/audio/audio.rs#L482) | Collected Arc handles | Same Arc reduction |
| [Keenwa](https://github.com/maxzhuravkov/keenwa/blob/025b670abe8b43d624629226f29519656b8da464/src/optimizer.rs#L1033) | Collected Rc handles | Final count preserved |

Three collection sites share two reductions. Along with the retained and
concrete cases this gives four distinct probes. The reduced tests do not
capture every use of a handle or establish safety elsewhere in the projects.
No directly observed downstream ownership incident was found.

## Prior evidence and replay

The [original lint PR](https://github.com/rust-lang/rust-clippy/pull/13858)
already discusses avoiding one clone. Searches of the Clippy issue and PR
tracker for manual_repeat_n, repeat_n with try_unwrap or strong_count, and
repeat_n with mismatched types did not establish priority or external
confirmation. All findings remain in this repository.

Run on Linux with Python 3.11+, rustup, network access and a trusted isolated
builder. Cargo builds pinned dependencies, including procedural macros.
The optional source pass only reads upstream files. The module pass compiles
the selected module without running the application.

```bash
set -e
for v in 1.85.0 1.86.0 1.101.0; do
  rustup toolchain install "$v" --profile minimal --component clippy
done
python3 benchmark/sites.py --sources
python3 benchmark/module_replay.py
```
