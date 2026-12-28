# P14 | Frozen transfer protocol, 21 December 2026

Evaluate the installed diagnose command from bbfe61d1559b1862c38635fa98728d9d8baa8df4.
No P13 implementation edits. No P12 parity example. Freeze this protocol
prior to searching for incident records, then freeze source reductions and
expected outcomes before execution. This is a purposive historical sample.
The selector knows the Rust ecosystem. "Unseen" means outside the development
example, with no attempt to establish training-data independence.

## Selection

Use four preselected Clippy families with different replacement APIs, in order:
manual_div_ceil, io_other_error, manual_repeat_n, unnecessary_map_or (the
is_none_or direction). Search GitHub for downstream minimum-version breakage,
CI failures or explicit maintainers' compatibility decisions for each.
Prefer a reported build failure with a source or fix link. Otherwise use a
documented upstream lint transition. Keep all four slots, including misses.
Record the distinction between historical reports and our own reduced
reproductions. No claim about the full distribution of Rust projects.

Construct a standalone, dependency-free one-site edition 2021 crate per slot
from the reported idiom, with behavioral checks. Use common old/new releases
covering the transitions and a supported older floor below stabilization.
For each slot, repeat with a floor supporting the replacement (adjust the
earlier lint pin as necessary to respect floor <= before). Report baseline
incompatibility explicitly. Include a multi-site refusal control and a
clean-source control separately. No swapping cases based on measured results.

## Independent endpoints

Run native Cargo on the original at the floor and Clippy on both releases with
warnings denied. Check the target code and location. Test the reference edit
against the minimum and newer release, then test declaring the minimum on
unchanged source. A confirmed repair opportunity needs a clean old baseline,
a new target failure, an edit accepted on new and rejected at the floor,
and a working manifest-only repair. Record the native auto-fix separately
where practical. Score tool diagnosis from reported location, code and floor
error against independent evidence. Apply each emitted patch to a fresh copy.
Require exact TOML policy change, unchanged Rust and lockfile, both lint gates
and passing behavior checks. Record invalid recommendations, abstentions,
setup failures and unresolved cases separately. Retain all attempted slots
in the denominator and report conditional coverage on confirmed opportunities.

Time both scripted native investigation and the installed command with
fresh build directories. Alternate their order across families. Preserve
raw logs and report separate verification costs. These one-shot wall times
exclude setup and human review. They do not measure labor savings.

Stop expansion on any invalid patch. Use uncovered cases to direct the next
decision. Treat any changes after execution as follow-up development with a
new evaluation set. Private internal acceptance only.
