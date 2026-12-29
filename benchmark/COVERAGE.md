# Does an added observation catch a missed failure?

This supplementary comparison leaves the [original protocol](PROSPECTIVE.md)
unchanged. That experiment uses its behavioral assertion as the Cargo test.
It cannot distinguish a kit finding from failure of that test. Two clients
already fail to compile on 1.101.0. Here we retain the three with passing
historical builds and disclose the exclusions (time and rustc-serialize).
Selection precedes exposure to stable 1.102.0. This is a separate cohort.

## Fixed comparison

Use Ubuntu 24.04 x86-64, Python 3.11+ and the registered crate versions
and checksums. Compare 1.101.0 with 1.102.0 twice on fresh runners. Use
1.80.0 and 1.101.0 for the historical rehearsal. Each client is one unit.

| Client | Added domain | Independent expectation |
| --- | ---: | --- |
| itoa | 65,536 signed 16-bit integers | Decimal text from Python |
| byteorder | 65,536 byte pairs | 256 times first byte plus second |
| unicode-segmentation | 3,279 strings of length 1–7 over a, b and U+0301 | One cluster for leading combining marks if present, plus one per base |

Only these bounded domains are covered. Results test the whole path including
input parsing, formatting and compilation. They do not localize a defect.

1. Run Cargo check, default Clippy and the original single assertion with
   the vector binary present. Require successful commands, zero Clippy warnings
   and a passing baseline for both enhanced checks.
2. Run the kit twice with fresh build directories. Compare the ordered output
   digest to the Python reference and verify both records offline.
3. Add a Cargo integration test running the same binary against the same
   reference bytes with a separate build directory. This controls for added
   coverage. A test and kit disagreement triggers investigation.
4. Count **added coverage** only if a new mismatch is seen by both enhanced
   checks while the original checks pass. Require agreement across runners on
   compiler identities, expected and observed digests and classifications.
   Report each runner separately over all three clients and over evaluable
   clients. Keep failed infrastructure, blocked builds and conflicting results
   visible. Never replace a client after exposure.

A positive count supports detection beyond the original client tests.
It gives no advantage over equally informed Cargo tests. A novel defect
also needs a minimized reproduction, an independently checked expectation,
and a dated search for prior reports. No absence-of-prior-knowledge claim
follows from a new mismatch alone. These clients do not run upstream suites
or measure labor. A zero count gives little information about rare events.

Run `python3 benchmark/holdout.py` for the rehearsal or add `--prospective`
for the registered pair after release. Install both corresponding stable
toolchains with Clippy first. Run from the repository root with network access
for locked dependency retrieval. The job emits VECTOR and COMPARISON records.
Any result other than stable requests review and exits nonzero.

## Historical rehearsal and execution

[Rehearsal](https://github.com/fraware/rust-semantic-interfaces/actions/runs/52475432027)
on 1.80.0 and 1.101.0 produced [six records](coverage-rehearsal.json).
All three clients passed on both releases, including the original assertions,
the added observations and matched Cargo tests. No Clippy warnings appeared.
The 134,351 inputs per release represent three correlated client measurements.
There were zero new mismatches. Neither release was held out.

The [supplementary workflow](../.github/workflows/coverage-study.yml) pins
[4c1ebae](https://github.com/fraware/rust-semantic-interfaces/commit/4c1ebae3df4773ccaccb4d677f4cef82e1e5631e)
for two fresh jobs at 10:37 UTC on 5 February 2027. Preserve each runner's log
including failures. If stable is delayed, record missing observations and
manually dispatch the identical comparison after release. Do not combine
these counts with the original five-client experiment.
