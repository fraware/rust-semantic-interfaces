# Which checks changed a maintenance decision?

[Recorded outcomes](outcomes.json) · [First corrected run](https://github.com/fraware/rust-semantic-interfaces/actions/runs/52473405039) · [Replay](https://github.com/fraware/rust-semantic-interfaces/actions/runs/52473664060)

Both runs agreed on the results below. CI compares the ordered records,
including diagnostic codes and compiler commits for the downstream study.
Elapsed times vary and are excluded from equality checks.

## Five downstream clients

Each row exercises a real crate through an isolated client. Only the compiler
distribution, including Cargo and Clippy, varies within a row. The same
[locked dependencies](dependencies.json) and [assertion](migrations.py)
apply throughout. Each cell covers Cargo check, Clippy and Cargo test. All
three agreed on success or build failure in each of the 15 cells.

| Crate | Assertion | 1.79.0 | 1.80.0 | 1.101.0 |
| --- | --- | --- | --- | --- |
| time 0.3.34 with parsing | Leap day ordinal | Pass | E0282 | E0282 |
| rustc-serialize 0.3.24 | JSON array encoding | E0310 | E0310 | E0310 |
| itoa 1.0.10 | Signed minimum formatting | Pass | Pass | Pass |
| byteorder 1.5.0 | Big-endian read | Pass | Pass | Pass |
| unicode-segmentation 1.12.0 | Combining accent forms one grapheme | Pass | Pass | Pass |

Among ten adjacent comparisons, seven started from a passing build. One
introduced a build failure, already visible with Cargo. Six passed on both
sides, with no new assertion failure. Three inherited build failures.
No test ran through a failed build. This sample provides no evidence of
additional behavioral detection. It covers five API clients, with no
claim about full upstream suites, feature combinations or ecosystem rates.

## Seven historical warnings

We selected all seven Clippy transitions in the [register](REGISTER.md).
On each affected release the original reduction passed Cargo check and
its exercise test. Default Clippy emitted the target lint in four cases.
Forcing that lint produced a diagnostic in all seven. We applied a single
unambiguous suggestion group in a temporary copy, including lower-confidence
suggestions only as experiments. Six edits were available.

| Report | Default lint | Applicability | Cargo check after edit |
| --- | --- | --- | --- |
| 10870 | Yes | MachineApplicable | E0382 |
| 13578 | Yes | No eligible group | Unmeasured |
| 13900 | No | MachineApplicable | E0382 |
| 14013 | No | MachineApplicable | E0015 |
| 14091 | No | MachineApplicable | E0015 |
| 14833 | Yes | MaybeIncorrect | E0277 |
| 15176 | Yes | MaybeIncorrect | Parse error |

The additional step exposed six uncompilable edits, including four marked
machine-applicable. Ordinary Cargo check on the edited source detects the
same six. No edit reached a behavioral test. The incremental evidence concerns
validation of proposed edits, not a stronger compiler or detection of silent
behavior changes. Selection on historical warnings prevents estimating the
failure rate of Clippy suggestions in general.

## How many snapshots would need review?

The [40-report matrix](CLIPPY.md) gives 360 adjacent pairs. We excluded 58
with an unavailable observation on either side. Of 302 evaluable pairs,
49 changed in the normalized record of lint presence, messages, child messages
and edit groups. Edits include byte ranges, replacement text and applicability.

| Retained information | Changed pairs |
| --- | ---: |
| Normalized record | 49 |
| Presence and edits | 42 |
| Edits alone | 33 |
| Presence alone | 31 |

Presence alone hides 11 changes to edits. Keeping both yields 31 + 11 = 42
review triggers, seven fewer than the normalized record (14.3%). Those seven
message changes might matter to a user. This comparison measures snapshot
churn. It does not measure work hours or establish semantic equivalence.

### Field evaluation still needed

For consenting maintainers, enroll consecutive real upgrade tasks before
triage. Randomize comparable tasks within each project and maintainer to the
normalized view or the presence-and-edits view. Each person sees a task once.
Allow escalation to full logs and include escalation time in active review
minutes. Record interruptions separately, plus reruns, corrections and
reopened decisions over 30 days. Have a second reviewer adjudicate decisions
against full evidence without seeing assignment. Retain abandoned tasks.
Report differences by project with uncertainty clustered by maintainer and
project. Set a tolerable missed-regression margin and sample size before
enrollment. Claim savings only if time falls and the error bound meets that margin.

## Replay

Run from the root with Python 3.11+, rustup, network access and a clean
Ubuntu 24.04 environment. The two command groups also run in separate CI
jobs. The lint matrix installs its own releases. Only execute trusted crates.

```bash
set -e
for v in 1.79.0 1.80.0 1.101.0; do
  rustup toolchain install "$v" --profile minimal --component clippy
done
python3 benchmark/migrations.py

python3 benchmark/lints.py
python3 benchmark/burden.py
rustup toolchain install 1.70.0 --profile minimal --component clippy
python3 benchmark/natural.py
```

The [prospective study](PROSPECTIVE.md) uses a separate frozen revision.
Historical measurements played a role in client selection and harness
debugging. They are exploratory.

## Local timing pilot

[review.py](review.py) measures time to an initial decision on two distinct,
comparable real tasks per consenting reviewer and project. Assign one full and
one reduced view randomly, independently randomizing task order. Each task
appears once. Enroll consecutive eligible pairs before seeing the assignment.
Keep an external enrollment log including interrupted and missing sessions.
Keep all participant files in a private directory outside the checkout.
The script sends no data and stores no diagnostic text in the results.

Provide a JSON array with exactly two task objects. Use opaque unique `id`
strings, a neutral `context` describing the code and expected behavior, and
`before` and `after` objects. Each observation contains a boolean `present`
and arrays `edits`, `messages` and `children` following [lints.py](lints.py).
Use reviewed source excerpts and retain full evidence for adjudication.
Exclude unavailable observations before randomization. Avoid leaking the
messages into the shared context. A coordinator prepares the files.
Use a private terminal with Python 3.11 or later.

```bash
umask 077
python3 benchmark/review.py run ~/pilot/tasks.json ~/pilot/session.jsonl
python3 benchmark/review.py score ~/pilot/session.jsonl ~/pilot/key.json --tasks ~/pilot/tasks.json
```

Choose `act` when the upgrade needs corrective action and `accept` otherwise.
Use `full` to see additional detail, `pause` only for interruptions, and
`abandon` for unresolved tasks. Include investigation and reruns in the timer.
An independent reviewer receives the original full task files without the
session log or assignments. They supply a JSON object mapping both task IDs
to adjudicated decisions (`act` or `accept`). Resolve disputed labels before
scoring. Never use the participant's answer as ground truth.

Report paired reduced minus full time, errors, missed actions, escalations,
abandonments and missing tasks. Timing includes display and depends on honest
pause reporting. A negative difference in one pair is descriptive. Track
subsequent corrections and reopened decisions for 30 days separately. This
tool measures initial review only. No human observations are included here.


Keep the original task file byte-for-byte unchanged. Scoring checks the session
digest and task IDs, rejects duplicate JSON fields and invalid timings, and
excludes paused time even on interrupted sessions. This catches accidental
packet mix-ups. It provides no independent authentication of participant logs.

### Paired analysis

Keep one private directory per randomized block, with tasks.json, session.jsonl
and key.json. Assign globally distinct opaque task IDs. Include every enrolled
block once, in enrollment order. Run from the checkout with Python 3.11+.

```bash
python3 benchmark/field.py ~/pilot/block-*
```

The report gives complete-pair median active time differences in seconds and
counts errors separately. Missing and abandoned tasks count as zero or one
possible missed action to bound the difference in missed-action counts.
Retain the external enrollment log. The script cannot detect omitted directories.

For 1–20 fully observed blocks, the report also enumerates the two-sided
randomization tail for the absolute sum of paired differences rounded to
milliseconds. Divide extreme by assignments. This tests the sharp null of
no assignment effect on any task, conditional on task order, assuming independent
fair within-block assignment and no interference or carryover. It does not
test the median or establish acceptable error rates. With any missing outcome
or more than 20 blocks the tail is omitted. Do not select blocks after review.
This pilot does not cover the planned 30-day follow-up or total labor.
