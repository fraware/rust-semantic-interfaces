# A4 prospective application cost and maintenance protocol (draft, 17 December 2026)

This is a pre-analysis protocol, not measured evidence or a reviewer-approved performance budget. A3 and native validation must be resolved before interpreting candidate measurements. Freeze any changes before observing comparative performance; record amendments and reasons. No external reviewer has agreed to a threshold.

## Questions and estimands

1. Does the extraction migration preserve observable verification coverage and outcomes on each chosen workload? Check identity, skip reason, outcome category, diagnostic control, not just totals.
2. How much does compiling/running real Kani workloads cost under the stock/original (A), patched/original (B), patched/migrated (C) treatments? Estimate B-A (library intervention) and C-B (consumer migration); A-C total. Report absolute times and ratios. These are matched effects for pinned workload and environment only.
3. Does the new boundary actually remove maintenance coupling? Count the removed direct required-constant extraction call site, remaining rustc_private imports, call sites and semantic dependencies in the touched function and worklist. Compare actual provider-update adaptations, not code length alone.

## Workload selection and eligibility

- Positive/negative existing pinned Kani cargo_autoharness_generics (23 selected, nine reported skips); const_eval_error as correctness-only negative control, not primary speed target.
- For application relevance, use the three purposive existing library crates from E7a (arrayvec 0.7.6, smallvec 1.15.1 with const_generics/const_new, num-traits 0.2.19), with exact lock and features. Before timing, determine whether actual cargo kani autoharness can run them within a documented fixed resource envelope and whether upstream harness/argument defaults support their APIs. They are candidate workloads, not guaranteed eligible. Do not select based on favorable arm timings. Record all exclusions, failures, coverage and reasons; if no external library is feasible, report that limitation rather than generalize fixture performance. A nontrivial representative workload and downstream review remain necessary.
- All arms use the same Rust/Kani/Charon/CBMC pins, upstream fixture, target, tool options, lockfile bytes and build profile; preserve provenance and artifact hashes. Clean builds before timing, no test injection, stock wrapper absent. Current sysroot lock-byte checks are not a hermetic guarantee.

## Timing design

Separate compiler/tool build cost (one clean build per arm per independent block) from verification execution. Define cold application run as a fresh application target directory with dependencies already fetched and prebuilt identical toolchain/sysroot for that arm; warm run as same arm and target directory after an untimed warmup. No conflation with OS page cache or first network download. If workload compilation is reused in warm condition, report that fact; do not claim warm run measures compiler overhead. Disable unrelated jobs on the runner where feasible, record CPU model, cores, RAM, OS, tool versions and timestamps. Fixed concurrency/timeout/CBMC flags; no opportunistic tuning after comparison.

Proposed 12 matched blocks per workload/temperature (six permutations of A/B/C, each twice; order randomly shuffled with fixed seed before data collection). If hosted CI budget limits this, freeze reduced block count before measurement, report exact achieved sample and no precision claim beyond data. Use GNU time -v or equivalent for wall, user+system CPU and max RSS; max RSS is not summed concurrent process-tree memory. Process-tree aggregate memory would need cgroup sampling, separately defined. Preserve per-block raw output and counters. No benchmarking claim from existing warm microbenchmarks or from CI step duration. Preserve every timeout, abort and outcome mismatch; do not discard as outlier absent preregistered infrastructure rule. If outcome mismatch, pause speed interpretation.

For each matched pair report median paired log ratio (exponentiate), median absolute paired difference, all per-block observations, and paired block-resampling interval with fixed seed (descriptive uncertainty; 12 blocks still small, no claim of independent samples if same host). If fewer than six complete blocks, report raw pairs only. Include timeouts as censored/failure outcomes separately, not as artificially short successful runs. Distinguish application runtime, peak RSS and adaptation burden; do not combine without justified weights. No arbitrary pass/fail slowdown threshold: obtain maintainer/owner budget before claiming acceptability.

## Maintenance corpus protocol

Freeze a bounded historical window of automated Kani nightly upgrades and enumerate all recorded attempts (successful, failed, retried, infrastructure-only, unavailable). Unit: distinct attempted Rust-pin transition and initial Kani revision, with retries nested; report both attempts and distinct transitions. Retain issue/workflow/commit links, date, old/new Rust and Kani pins, failure category, source edits needed, whether affected semantic sites are in the candidate's actual dependency scope. Do not use issue-open duration as engineer labor. Use purposive known examples only to develop taxonomy, not prevalence. Compare internal extraction and migrated interface on selected transitions with actual source adaptation and matched outcomes; a changed upstream API unrelated to required constants is a negative control. If no qualifying transition affects this extraction, report zero observed preventable breakages in the sampled window, not a benefit.

## Review and stop conditions

A4 exit needs actual measured representative workloads, raw matched evidence, precise maintenance dependency assessment and a reviewer-agreed budget. Reject unexplained semantic/coverage changes; if costs or maintenance benefit do not justify the interface, reconsider or stop. A1/A3 remain separate; no claim of adoption, empirical ecosystem independence or scientific novelty follows.
