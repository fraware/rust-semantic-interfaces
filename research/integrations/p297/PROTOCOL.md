# P29.7 discovery protocol

Hifitime is a known development history. Its later checked-arithmetic
revision and its extreme-year input were previously inspected. Never score
it as a holdout.

Freeze the generator, tests, selector policy and experiment driver before
choosing historical targets. Select at most one single-parent-distance arithmetic fix per
repository from chronotope/chrono, paupino/rust-decimal, BurntSushi/jiff and pydantic/speedate. Search for
overflow first, then panic, up to 25 matches per term. Use the first match
with a repair-related message, a production Rust edit under src and an integer-argument fallible
public function in a touched parent file. Skip documentation-only edits
and edits solely to tests. The automated selector sees metadata and filters
paths. Return only parent revisions to the discovery driver. Do not feed
target paths, corrective changes, test names or functions to extraction.
Reveal corrections only after discovery logs are fixed. No independent
custodian. This design deliberately enriches the sample for relevant fixes.

Inspect src recursively. Rank integer-only public free functions and
associated constructors returning Option or Result. Retain up to eight.
The executable property is totality under debug overflow checks, allowing
either variant of the return. A panic is a candidate discrepancy until
reviewed against documented preconditions and the upstream correction.
Do not score a compile failure, zero executions, or timeout as a pass.

Compare up to 64 calls per API per schedule, in the same compiled test
binary. Share the API ranking and literal seeds with targeted Rust tests.
Use deterministic Proptest draws with a boundary mixture as a separate
property-based sampler. Record duplicate inputs and time spent generating
them. No shrinking or repeated seeds. Run a symbolic Kani check on the top
API and separately replay the first native panic when present. Cap each
Kani invocation at 120 seconds. Kani explores a different domain at a
different cost. Never treat a concrete replay as independent discovery.

For each reported discrepancy preserve the old input tuple and run it
unchanged after disclosure. Count a repaired discrepancy only when the
upstream change supports the mechanism. Include negative or unresolved
cases. Sum command times separately from wall time. Do not infer human
savings, custody, statistical generalization or soundness from these runs.
