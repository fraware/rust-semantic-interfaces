# P10 — Native Kani and Clippy consumer integrations

**Private research execution, 19 December 2026.**

The project goal is to make independently maintained Rust analysis and
verification tools less expensive to validate and evolve. P0–P9 established a
narrow typed semantic lookup and pinned source outcome checks. Compatibility
Kit v0.1 established a strict task-relative CLI, evidence report, and
independent artifact replay. This P10 tranche tests the **same unchanged
compatkit core** against two existing, independently developed Rust tools.

## Selected users and actual tools

### Clippy — compiler diagnostics, low adoption friction

- Native entry point: `cargo clippy --message-format=json --all-targets`.
- Registered source: two tiny local Cargo crates; one has a known len_zero
  warning and one deliberately does not.
- Corpus: 2 tasks across November 23 and December 18 Rust compiler pins,
  four real Clippy executions per CI campaign.
- Expected semantic fact: whether a clippy::len_zero lint appears, counting
  each distinct source site once, plus its source-site count.
- An intentionally modified variant changes the code pattern and keeps the
  original positive semantic oracle unchanged; the kit **must report
  semantic_regression** on each of the two Rust compilers.
- Toolchain and original native Clippy JSON output are recorded. The adapter
  excludes a malformed or incomplete Cargo JSON build and unexpected errors.
- First registered [CI 50525489097](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50525489097)
  failed: the positive lint appeared twice in native logs because --all-targets
  checked both library and test targets. This was a real consumer adapter
  counting error, not a compiler change. The original failure and source are
  preserved.
- After source-location deduplication, [CI 50525915134](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50525915134)
  passed the native Clippy test and independent archive replay.
- [CI 50526097550](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50526097550)
  passed the native Clippy run and **fault-injection control**: two genuine
  source mutations were correctly diagnosed as semantic regressions and two
  unchanged controls stayed passing; both the successful and deliberately
  failed compatibility reports were independently replayed.
- Source: [Clippy adapter](../integrations/clippy/README.md).

### Kani — actual formal verification verdicts, nontrivial installation

- Native entry point: pinned stock Kani `scripts/kani` + CBMC 6.11.0,
  Kani's own build-dev and exact pinned Charon submodule.
- Two compiler/source pairs: historical Kani main 9bf41c8 with November 23
  Rust commit 137d1d49; **unmerged**, previously inspected Kani proposal
  e5998cb with December 18 Rust commit 78147363.
- Exact original Kani source fixture Git blobs registered before execution.
  Six selected real upstream proof harnesses are expected SUCCESSFUL and one
  locally mutated false assertion is expected FAILED.
- Native Kani output is parsed independently of the kit's task-relative
  oracle. A failing proof with a genuine failed property remains a meaningful
  semantic observation; a compiler crash, missing harness, vacuous output
  or tool execution failure invalidates the run.
- Source: [Kani adapter](../integrations/kani/README.md).
- Its CI verdict and archived evidence must be separately recorded after
  completion. Prior P2/P4 successes are contextual precedent, **not** a
  substitute for the compatibility-kit end-to-end run.

## User value and cost accountability

Clippy demonstrates that the kit supports **native static-analysis diagnostics**,
including correcting a real ambiguity caused by duplicate target compilation.
Kani tests whether it also supports **native proof outcomes**, keeping
verified/refuted obligations distinct from infrastructure errors.

These two projects are existing Rust tools. The adapters and specific cases
were created by us; this is **not independent third-party maintainer adoption**.
Both previously tested Rust compiler versions were known before this pilot.
In particular, Kani's December proposal is not the first prospective landed
toolchain transition.

The next decision must quantify integration friction: number of adapter source
lines, Rust toolchain components, external backend installs, per-version
build cost, no-op/changed semantic run durations and number of actual user
problems diagnosed that existing tools do not already solve. CI wall time is
observable; human maintenance labor is unknown absent direct measurement.
We should not claim a positive net economic benefit from task repetition.

Acceptance conditions:
1. Genuine native tool invocations with exact compiler identities.
2. Meaningful positive and deliberately negative semantic outcomes.
3. No semantic result inferred from compiler success alone.
4. Original process stdout/stderr and source fingerprints preserved.
5. The kit's independent replay verifies success and intentional failures.
6. All failure/fix iterations retained and scope-limited.

No upstream submissions, outside maintainer contact, changes to main, or
Rust compiler provider API changes are authorized by this private study.
