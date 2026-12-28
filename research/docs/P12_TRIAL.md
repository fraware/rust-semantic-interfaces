# P12 facilitator protocol | Diagnosis pilot

No participants enrolled. Treat anyone familiar with this case, its solution,
these notes or the reports as ineligible. This includes the project authors.
Use consenting Rust maintainers. Keep session records private and local.
Obtain separate authorization for outreach. Avoid identifying information.

## Question and allocation

Does adding registry-aware kit evidence to ordinary CI shorten time to a
correct diagnosis and actionable patch proposal? This pilot measures a
narrower endpoint than the frozen end-to-end maintenance question. An actual
repair study also needs editing, reruns, successful validation, onboarding
and recurring configuration cost.

Use the same prebuilt artifact, isolated console, plain text editor and
15-minute budget for each participant. Explain the task format and local
storage before consent. Provide no hints. Run once per person, never reroll
an assignment. No answer lookup, AI assistance or live builds in this pilot.
The randomized arm receives either rendered native diagnostics or the same
packet plus the two strict case summaries. The upstream comment is retained
in both views and hints at the answer. This limits generalization.

```bash
python3 integrations/clippy/history/trial.py p12-evidence /private/path/anonymous-session.jsonl
```

Show only the console. Keep both evidence directories and results private.
Each submission is timestamped on Enter. Participants choose whether to
submit further attempts, with no feedback. At the deadline press Enter to
record timeout if the console is waiting for an attempt. A /stop withdrawal
takes precedence. Remove withdrawn records and respect consent terms.
The local log contains the arm and packet. Give scorers only the attempt text,
stripped of identifying details, arm labels and timing.

## Scoring and decision

Two internal scorers independently check the first complete answer. Resolve
differences with the archived builds. Require all of the following.

1. Locate the parity test in src/lib.rs and name the newly active diagnostic.
2. Explain the change in availability and why the proposed method breaks 1.86.
3. Give an actionable patch preserving parity and both CI policies. The tested
   reference declares the minimum version and keeps modulo. Accept alternatives
   only after independent validation on all four pins. Reject blanket warning
   suppression or raising the minimum version.
4. Describe checks for the compatibility floor and both Clippy versions.

Score elapsed seconds to the earliest fully correct attempt, capped at 900
for unsuccessful sessions. Report completion fractions, wrong attempts,
withdrawals, and individual capped times by arm. Compare mean capped time
(native minus augmented) with uncertainty. A shorter time among successful
participants alone is subject to selection bias. Keep the pilot descriptive.
Choose an independent confirmatory sample size and meaningful minimum benefit
from pilot variance and observed setup costs prior to further recruitment.
No savings claim until a separate end-to-end study measures and recovers
the additional setup and review costs across representative tasks.
