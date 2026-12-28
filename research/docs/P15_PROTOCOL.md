# P15 | Frozen repair candidate and transfer protocol

21 December 2026. Candidate [1e9f0a5](https://github.com/fraware/rust-semantic-interfaces/commit/1e9f0a5ad98d95020238006eab6530c8277590bf)
is fixed before downstream case search. P12 through P14 are development
evidence. The P14 archive and frozen implementation retain their original
scores. Qualification needs all four P14 primary patches and both repeated
reported floors independently validated, explicit compatible suggestions
for all four supporting versions and both safety controls intact. If it
fails, retain the failure. No product edits during new-case evaluation.

## New sample

Select four new downstream projects from GitHub commit search, one per
preselected replacement idiom in this order.

1. Option::inspect or Result::inspect (manual_inspect).
2. C string literals (manual_c_str_literals).
3. std::ptr::dangling or dangling_mut (manual_dangling_ptr). Use only a
   pointer value comparison, with no memory access.
4. Option::is_some_and (unnecessary_map_or). This is a new API direction
   in a previously studied family. Report separately.

Prefer a documented minimum-version correction, then an explicit CI
or policy decision. Fall back to an upstream test if needed. Retain all
slots. No substitution on unfavorable execution. Pin source links, exact
reductions, supporting versions and compiler identities before live tests.
We know the APIs. No model-training independence or random sampling claim.

## Independent outcomes

Use edition 2021, one dependency-free crate and a behavioral test per slot.
Compare Rust 1.69 against 1.90, initially with 1.69 as minimum. Repeat
with a floor supporting the API and that release as earlier Clippy.
Same-site reference expressions come from the API contract or historical
fix, independently of CLI output. Test the reference edit on both endpoints.
Record automatic fixes separately. If a reference edit cannot even parse
on the older release, preserve that as a floor failure if Cargo reports a
located error. Do not prescribe an error number when syntax is unavailable.

Confirm an opportunity only if original tests pass on both releases, the
old lint gate passes, the new gate rejects the intended lint at the
registered line, the reference edit passes the new lint and behavior
checks and fails at the relevant location on the minimum, and an isolated
manifest declaration passes both lint and behavior gates. Apply every CLI
patch to a new copy. Require unchanged source and lockfile, exact TOML
policy change, matching diagnosis and passing independent gates. Count
unresolved cases, abstentions, unsupported suggestions, invalid patches
and controls separately. No partial credit for incomplete diagnoses.
Report both the all-slot denominator and the confirmed opportunity count.

Alternate native and CLI order by slot. Record one-shot process times,
verification and automatic-fix overhead separately. No claims of human
time savings. Reproduce the final observations in a separate CI run.
Stop rollout on any inappropriate patch. Hold additional product changes
for a future revision and new evidence.
