# P15 | Fresh case lock

[Protocol](P15_PROTOCOL.md) · [Executable inputs](../integrations/p15/cases.json)

Search used GitHub commit queries for manual_inspect, manual_c_str_literals,
ptr::dangling and is_some_and with MSRV. Reviewed the commit diffs and
selected matching downstream compatibility or CI decisions. We reconstruct
the prior idioms, including cases where maintainers chose newer APIs.
No claim that 1.69 was every project's supported floor.

- [clippy::manual_inspect](https://github.com/heicfast/diskgenie-v2/commit/d6a5e2c1a01ebe1ebf38dd478d1306dfdfc5826c) — Option passthrough with an observable side effect. A counter replaces the project-specific update. Supporting compiler 1.76.0.
- [clippy::manual_c_str_literals](https://github.com/Nemo-010/confmask/commit/399f0a01a4c8eeb860e012f5ffd2c98cf025a5bc) — NUL-terminated constant. Simplified the conversion to a checked unwrap. Supporting compiler 1.77.0.
- [clippy::manual_dangling_ptr](https://github.com/xom11/beckon/commit/615ecc5b71bc639962039441e76d755b694dacee) — Resource ID represented by a pointer value. No dereference. The replacement is predicted to change the value, so count its behavioral failure separately. Supporting compiler 1.84.0.
- [clippy::unnecessary_map_or](https://github.com/zakarumych/gpu-descriptor/commit/dac4d8c4f0446d1f19f708f72c879f0c35580dde) — Capacity predicate with integer arguments. New direction within the P14 map_or family. Supporting compiler 1.70.0.

All target expressions are on line 2. Use 1.69.0 and 1.90.0 for the
primary slots. A supporting control uses its minimum for the first gate.
The reference edit is the new idiom, never an assumed behavior-preserving
fix. Record its tests on 1.90 even if the primary experiment is inconclusive.
A failure of reference behavior disqualifies the reference as a repair,
not a manifest-only candidate retaining the original Rust source. A policy
repair must pass every independent gate in the frozen protocol. A reference
floor failure requires at least one located error on line 2 and no other
source line. The error code may be absent on syntax errors. Compare the
CLI evidence with native gates, and with automatic edits when available.
The old and new compiler releases bracket changes. They do not establish the
exact introduction commit. No adjustment of cases after measurements.
