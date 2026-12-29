# Clippy history

The [screening run](https://github.com/fraware/rust-semantic-interfaces/actions/runs/52417731268)
compiled 40 separate small programs on 10 releases. Each row links to the
upstream report that motivated the probe. Run `python3 benchmark/lints.py`
on GNU/Linux x86-64 with rustup to install those toolchains and check all 400
outcomes against [the pinned matrix](lints.json). The script compiles metadata
and forces the named lint to warning level. It does not execute probe binaries.

**25** probes produced a named warning and later compiled quietly with the
lint still available. **6** of those also compiled quietly on an earlier
supported release. For the other 19, the sample identifies a warning removal
only. A changed diagnostic by itself establishes neither the cause of the
change nor the correctness of a suggested edit. Several reports concern
related lints. Counts refer to issue-linked probes, not distinct root causes.

Read each pattern from left to right in this order.

1.69.0 · 1.75.0 · 1.81.0 · 1.83.0 · 1.85.0 · 1.86.0 · 1.87.0 · 1.88.0 · 1.89.0 · 1.91.0

- `w` reports the named warning.
- `q` compiles with the lint available and no matching diagnostic.
- `a` means the driver did not list the lint.
- `r` means the source failed compilation.

| Report | Lint | Pattern | Evidence |
| --- | --- | --- | --- |
| [11299](https://github.com/rust-lang/rust-clippy/issues/11299) | `needless_pass_by_ref_mut` | `aqqqqqqqqq` | No recovery observed |
| [11561](https://github.com/rust-lang/rust-clippy/issues/11561) | `needless_pass_by_ref_mut` | `aqqqqqqqqq` | No recovery observed |
| [13578](https://github.com/rust-lang/rust-clippy/issues/13578) | `extra_unused_lifetimes` | `qqqwqqqqqq` | Onset and recovery |
| [13776](https://github.com/rust-lang/rust-clippy/issues/13776) | `needless_late_init` | `qqqqqqqqqq` | No recovery observed |
| [13795](https://github.com/rust-lang/rust-clippy/issues/13795) | `shadow_unrelated` | `wwwwqqqqqq` | Warning removed |
| [13883](https://github.com/rust-lang/rust-clippy/issues/13883) | `manual_assert` | `wwwwwwwwww` | No recovery observed |
| [13900](https://github.com/rust-lang/rust-clippy/issues/13900) | `redundant_clone` | `qwwwwwwqqq` | Onset and recovery |
| [14013](https://github.com/rust-lang/rust-clippy/issues/14013) | `missing_const_for_fn` | `qqqqqwqqqq` | Onset and recovery |
| [14054](https://github.com/rust-lang/rust-clippy/issues/14054) | `arithmetic_side_effects` | `wwwwwwwwww` | No recovery observed |
| [14091](https://github.com/rust-lang/rust-clippy/issues/14091) | `missing_const_for_fn` | `qqqqqwqqqq` | Onset and recovery |
| [14099](https://github.com/rust-lang/rust-clippy/issues/14099) | `match_bool` | `wwwwwwwwww` | No recovery observed |
| [14148](https://github.com/rust-lang/rust-clippy/issues/14148) | `needless_option_as_deref` | `wwwwwwqqqq` | Warning removed |
| [14189](https://github.com/rust-lang/rust-clippy/issues/14189) | `manual_slice_fill` | `aaaaawqqqq` | Warning removed |
| [14192](https://github.com/rust-lang/rust-clippy/issues/14192) | `manual_slice_fill` | `aaaaaqqqqq` | No recovery observed |
| [14201](https://github.com/rust-lang/rust-clippy/issues/14201) | `unnecessary_map_or` | `aaaawwwwww` | No recovery observed |
| [14255](https://github.com/rust-lang/rust-clippy/issues/14255) | `missing_asserts_for_indexing` | `awwwwwwqqq` | Warning removed |
| [14377](https://github.com/rust-lang/rust-clippy/issues/14377) | `shadow_unrelated` | `wwwwwwwqqq` | Warning removed |
| [14474](https://github.com/rust-lang/rust-clippy/issues/14474) | `needless_return` | `wwwwwwwwww` | No recovery observed |
| [14562](https://github.com/rust-lang/rust-clippy/issues/14562) | `should_implement_trait` | `wwwwwwwwww` | No recovery observed |
| [14577](https://github.com/rust-lang/rust-clippy/issues/14577) | `unused_unit` | `wwwwwwwwwq` | Warning removed |
| [14607](https://github.com/rust-lang/rust-clippy/issues/14607) | `needless_lifetimes` | `wwwwwwwqqq` | Warning removed |
| [14704](https://github.com/rust-lang/rust-clippy/issues/14704) | `unused_async` | `rwwwwwwwqq` | Warning removed |
| [14716](https://github.com/rust-lang/rust-clippy/issues/14716) | `manual_unwrap_or_default` | `aawwwwwqqq` | Warning removed |
| [14754](https://github.com/rust-lang/rust-clippy/issues/14754) | `needless_match` | `wwwwwwwwqq` | Warning removed |
| [14833](https://github.com/rust-lang/rust-clippy/issues/14833) | `unnecessary_to_owned` | `qqwwwwwwqq` | Onset and recovery |
| [14929](https://github.com/rust-lang/rust-clippy/issues/14929) | `range_zip_with_len` | `wwwwwwwwww` | No recovery observed |
| [14930](https://github.com/rust-lang/rust-clippy/issues/14930) | `print_literal` | `rrrrrrrrrr` | No recovery observed |
| [14932](https://github.com/rust-lang/rust-clippy/issues/14932) | `identity_op` | `wwwwwwwwwq` | Warning removed |
| [14934](https://github.com/rust-lang/rust-clippy/issues/14934) | `borrow_deref_ref` | `wwwwwwwwwq` | Warning removed |
| [15029](https://github.com/rust-lang/rust-clippy/issues/15029) | `double_ended_iterator_last` | `aaaaawwqqq` | Warning removed |
| [15032](https://github.com/rust-lang/rust-clippy/issues/15032) | `needless_match` | `wwwwwwwwqq` | Warning removed |
| [15051](https://github.com/rust-lang/rust-clippy/issues/15051) | `manual_ok_err` | `aaaaawwwww` | No recovery observed |
| [15068](https://github.com/rust-lang/rust-clippy/issues/15068) | `needless_range_loop` | `wwwwwwwwwq` | Warning removed |
| [15169](https://github.com/rust-lang/rust-clippy/issues/15169) | `missing_panics_doc` | `rrrwwwwwwq` | Warning removed |
| [15176](https://github.com/rust-lang/rust-clippy/issues/15176) | `unused_unit` | `qqqqqqqwqq` | Onset and recovery |
| [15204](https://github.com/rust-lang/rust-clippy/issues/15204) | `manual_is_multiple_of` | `aaaaaaaaaq` | No recovery observed |
| [15225](https://github.com/rust-lang/rust-clippy/issues/15225) | `arithmetic_side_effects` | `wwwwwwwwwq` | Warning removed |
| [15254](https://github.com/rust-lang/rust-clippy/issues/15254) | `manual_abs_diff` | `aaaaaaawww` | No recovery observed |
| [15305](https://github.com/rust-lang/rust-clippy/issues/15305) | `unused_async` | `wwwwwwwwwq` | Warning removed |
| [15309](https://github.com/rust-lang/rust-clippy/issues/15309) | `needless_range_loop` | `wwwwwwwwwq` | Warning removed |
