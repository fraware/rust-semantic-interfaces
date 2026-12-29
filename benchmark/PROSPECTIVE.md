# Frozen release comparison

Use the corrected freeze identified by the prospective workflow on an
x86-64 Ubuntu 24.04 runner after stable Rust 1.102.0 is published. Baseline
1.101.0 and candidate 1.102.0 must be unmodified official stable builds with
matching Clippy. No beta, nightly or alternative patch release qualifies.
The measurements concern these five clients, selected before the candidate
release, not a random sample of the ecosystem.

Install both releases with the minimal profile and Clippy. Run
`python3 benchmark/migrations.py --prospective`. Preserve the full output,
runner identity and commit. Repeat once on a clean runner. The five packages,
dependency digests and assertions are fixed in `dependencies.json` and
`migrations.py`. Each client is the unit of analysis. For each of Cargo
check, Clippy and the named behavioral assertion, classify pass to fail,
fail to pass, persistent failure or persistent pass. Treat nonzero status
with an unrelated tool failure as missing. Disclose all five, including
missing or conflicting results. No replacements or tuning after exposure.

Primary outcome is a newly failing behavioral assertion with clean candidate
compilation and no new Clippy warning. Count at most once per client and
report over all five, with the evaluable count separately. A failure already
present on the baseline never qualifies. Secondary outcomes include build
transitions and changes in warning counts. Report the two trials separately
and investigate disagreements before claiming a finding. Time measurements
are descriptive and do not estimate maintainer labor. No superiority or
significance claim follows from a zero event count.

## Before-release amendment

The original b730cc0 protocol omitted optional transitive lockfile entries for
time. Cargo rejected the lock before running any trial. The corrected freeze
includes time.lock generated on 1.79 and checks the same registered pins.
All five clients, candidate, baseline and decision criteria are unchanged.
New Clippy warnings are operationalized as an increase in the warning count.
The comparison cannot distinguish a replacement warning with the same count.
The harness now records missing clients and continues to the other clients.

## Execution

The corrected immutable revision is
[d4331cc](https://github.com/fraware/rust-semantic-interfaces/commit/d4331cce013faa1906457fa78a88fae94e4ce3a2).
The GitHub workflow schedules two separate runner jobs for 5 February 2027 at
10:17 UTC. The year guard prevents scheduled experiments in later years.
If the stable channel is delayed, rerun the identical workflow manually once
both releases are available and report the incomplete scheduled attempt.
The workflow reads repository contents and leaves measurements in its job logs.
