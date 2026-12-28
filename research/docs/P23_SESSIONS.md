# First-exposure evaluation | prospective protocol

No participant data are in this repository. Do not recruit or run sessions
without appropriate authorization and consent. Use a separate custodian
and independent scorer. Keep assignments, judgments and logs private.

Before enrollment the custodian selects unseen downstream incidents,
pins both toolchains and repository states, and freezes expected behavior,
allowed migrations, negative controls and held-out validation commands.
Exclude all published project examples. Include both equal-output changes
and deliberately acceptable migrations. Predeclare sample size, accuracy
margin and minimum worthwhile labor saving before seeing outcomes.

Within incident and experience strata, randomly allocate equal numbers
of distinct first-time participants to native or kit. Use a fresh opaque
trial ID per person. Record every assignment before exposure. Both arms
get the same machine, user requirement, native Rust tools, typed assertions,
diagnostics, targeted tests and documentation. The kit arm can also use
the observer. Charge all additional setup, investigation, false alarms,
attempts and validation. Start the facilitator clock at task disclosure.

    python3 integrations/p21/session.py native x001 private/logs/x001.jsonl

Run once per trial with the assigned arm. Enforce 1800 seconds externally.
The timer records on input. Abort or timeout counts as unresolved. Preserve
failures. Use preserve for restoring required behavior, migrate for an
authorized change and no_change for an already acceptable state.

A custodian strips arm clues from the submitted decision and proposed
product diff. Keep the timer and tool logs away from the scorer. The scorer
uses the frozen acceptance tests on both pins and returns the expected
action and whether the submitted state was validated. Record any breach
of blinding. Freeze judgments before joining them to allocation records.

One JSON object per line in private/plan.jsonl follows this example.

    {"trial":"x001","participant":"p001","arm":"native"}

The corresponding private/judgments.jsonl format is

    {"trial":"x001","expected":"preserve","validated":true}

Run python3 integrations/p23/sessions.py private only after collection.
The scorer rejects incomplete inventories and duplicate participant IDs.
It cannot establish consent, randomness, prior knowledge or independence.
Reconcile every assigned trial with the custodian before analysis. Report
attrition and keep failed sessions in the denominator. The primary metric
is time to validated correct decision capped at 1800 seconds, charging the
full cap for wrong, unvalidated and unresolved outcomes. Report correctness
and failed attempts alongside time. Estimate uncertainty by incident and
allocation block before making an adoption decision. The script supplies
descriptive totals only.
