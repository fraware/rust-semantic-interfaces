# Historical regression register

This retrospective register tracks 25 distinct upstream reports. Ten have a
local witness showing an earlier state, a changed decision and a later return
to the earlier state. Fifteen have upstream evidence only. Neither upstream
acceptance nor a reproduced transition establishes the correctness of a
particular edit. No third-party source is bundled with this register.

## Reproduced transitions

The three releases in each row are sampled observations. Source, exact
compiler identities and outcomes are in [the compiler matrix](baseline.json),
[the edit experiment](consumer.py) and [the Clippy matrix](lints.json).
The Clippy cases focus on presence of a named diagnostic. Multiple issues
might share an implementation cause.

| Upstream | Decision | Earlier | Changed | Recovered |
| --- | --- | --- | --- | --- |
| [137128](https://github.com/rust-lang/rust/issues/137128) | Raw constant identifier | 1.68 | 1.69 | 1.91 |
| [115423](https://github.com/rust-lang/rust/issues/115423) | Formatting literal overflow | 1.70 | 1.71.1 | 1.81 |
| [114730](https://github.com/rust-lang/rust/issues/114730) | Unused associated constant | 1.70 | 1.71.1 | 1.81 |
| [10870](https://github.com/rust-lang/rust-clippy/issues/10870) | Necessary conditional clone | 1.69 | 1.70 | 1.91 |
| [13578](https://github.com/rust-lang/rust-clippy/issues/13578) | Lifetime in a where bound | 1.81 | 1.83 | 1.85 |
| [13900](https://github.com/rust-lang/rust-clippy/issues/13900) | Clone of an opaque argument | 1.69 | 1.75 | 1.88 |
| [14013](https://github.com/rust-lang/rust-clippy/issues/14013) | Const suggestion through Arc dereference | 1.85 | 1.86 | 1.87 |
| [14091](https://github.com/rust-lang/rust-clippy/issues/14091) | Const suggestion through ManuallyDrop | 1.85 | 1.86 | 1.87 |
| [14833](https://github.com/rust-lang/rust-clippy/issues/14833) | Borrowed hash-set key | 1.75 | 1.81 | 1.89 |
| [15176](https://github.com/rust-lang/rust-clippy/issues/15176) | Unit lint in a trait object | 1.87 | 1.88 | 1.89 |

## Upstream evidence awaiting local reproduction

These reports were selected from closed rust-lang/rust issues labelled
regression-from-stable-to-stable. Each linked merged PR references its report.
Some PRs add tests or revert changes. The merge SHA identifies the evidence
and is not necessarily the first corrected revision. Each row specifies the
observation to collect. A local reproduction needs a source-reviewed witness,
independently justified expectation, three toolchain identities and recorded
outcomes. Unsupported platforms and incomplete runs stay outside the numerator.

| Report | Observation to collect | Merged PR | Merge |
| --- | --- | --- | --- |
| [166229](https://github.com/rust-lang/rust/issues/166229) | Compile an iterator override on a projected associated type and record E0277. | [166340](https://github.com/rust-lang/rust/pull/166340) | [29f1b28fc4](https://github.com/rust-lang/rust/commit/29f1b28fc461f1f0d1537c3f2df49109bead64d2) |
| [164571](https://github.com/rust-lang/rust/issues/164571) | Check diagnostics for an export name placed on a provided trait method. | [166351](https://github.com/rust-lang/rust/pull/166351) | [fbc7345644](https://github.com/rust-lang/rust/commit/fbc73456446a0944bd99a0c56f144099edb50969) |
| [162109](https://github.com/rust-lang/rust/issues/162109) | Check closure argument inference in a transducer using the upstream UI test. | [164836](https://github.com/rust-lang/rust/pull/164836) | [d0577c2974](https://github.com/rust-lang/rust/commit/d0577c29745034ae97dc20ef83592f42c338f802) |
| [157565](https://github.com/rust-lang/rust/issues/157565) | Parse a contextual dyn identifier in a Rust 2015 trait object bound. | [157577](https://github.com/rust-lang/rust/pull/157577) | [0bd32c0e96](https://github.com/rust-lang/rust/commit/0bd32c0e9606f47e3bf06784dbd82cbbcce217aa) |
| [151791](https://github.com/rust-lang/rust/issues/151791) | Check layout calculation for an archived associated type with a rigid alias. | [151814](https://github.com/rust-lang/rust/pull/151814) | [3db13e22b7](https://github.com/rust-lang/rust/commit/3db13e22b7d584b3721467f16275156eb1324d10) |
| [150464](https://github.com/rust-lang/rust/issues/150464) | Check constant promotion for a borrow-checking cycle involving offset_of. | [150557](https://github.com/rust-lang/rust/pull/150557) | [53fb684f84](https://github.com/rust-lang/rust/commit/53fb684f84617b2a519e23469eab05aa04c7eeb0) |
| [149786](https://github.com/rust-lang/rust/issues/149786) | Render integer documentation and inspect target-width availability labels. | [156426](https://github.com/rust-lang/rust/pull/156426) | [33670e20c4](https://github.com/rust-lang/rust/commit/33670e20c4d27ae1384934af1a02a5d969e81cbe) |
| [147285](https://github.com/rust-lang/rust/issues/147285) | Check the higher-ranked lifetime constraint with unused assumptions. | [147299](https://github.com/rust-lang/rust/pull/147299) | [7950f244e7](https://github.com/rust-lang/rust/commit/7950f244e7ef55b61a83d12f4662be643cd182d6) |
| [134221](https://github.com/rust-lang/rust/issues/134221) | Run doctest extraction on an attribute containing a trailing comment. | [134260](https://github.com/rust-lang/rust/pull/134260) | [9451a6132a](https://github.com/rust-lang/rust/commit/9451a6132a447ef95384fb4ffa75974a6d05d74d) |
| [148347](https://github.com/rust-lang/rust/issues/148347) | Link a Wasm import across crate boundaries and inspect the module name. | [148363](https://github.com/rust-lang/rust/pull/148363) | [b93b0d2636](https://github.com/rust-lang/rust/commit/b93b0d263617cb40945aa70a0c26605b036e2c10) |
| [145185](https://github.com/rust-lang/rust/issues/145185) | Check unused-import diagnostics for a trait needed by method resolution. | [145396](https://github.com/rust-lang/rust/pull/145396) | [47b72a3455](https://github.com/rust-lang/rust/commit/47b72a3455b75c1e33aa211e516255752352681e) |
| [144060](https://github.com/rust-lang/rust/issues/144060) | Check whether an allowed dead-code lint on a trait propagates to its impl. | [144113](https://github.com/rust-lang/rust/pull/144113) | [8b1bf8af85](https://github.com/rust-lang/rust/commit/8b1bf8af850aacfd564682877e5039172918d749) |
| [142541](https://github.com/rust-lang/rust/issues/142541) | Check for a dead-code diagnostic on a private type implementing FromStr. | [164041](https://github.com/rust-lang/rust/pull/164041) | [89443daf3f](https://github.com/rust-lang/rust/commit/89443daf3f0191c8988086e9ddce9815787e7d9d) |
| [136777](https://github.com/rust-lang/rust/issues/136777) | Resolve rustdoc links to an item inlined under different names. | [162669](https://github.com/rust-lang/rust/pull/162669) | [4c79c88679](https://github.com/rust-lang/rust/commit/4c79c88679bc5c88d859e4f625c1f600904d4e2b) |
| [115377](https://github.com/rust-lang/rust/issues/115377) | Check glob resolution in the presence of an empty derive expansion. | [115269](https://github.com/rust-lang/rust/pull/115269) | [735bb7e5df](https://github.com/rust-lang/rust/commit/735bb7e5df185cc24e56533abd0bbab510931f6f) |
