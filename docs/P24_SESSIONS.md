# P24 | Custodian and scorer instructions

This is an unrun study. Follow the [P23 prospective protocol](P23_SESSIONS.md).
Keep participant materials outside the repository. Use a private directory
with restricted permissions and Python 3.11+. Do not reuse the P24 incidents
or give the scorer access to allocations or timing logs.

## Custodian

Obtain consent and confirm first exposure. Freeze incident checkouts, tests,
equally provisioned machines, experience strata, task descriptions, analysis
plan, sample size and adoption criteria before allocating. Save one JSON
line per anonymous participant in private/roster.jsonl. Example format only.

    {"participant":"opaque01","incident":"caseA","experience":"regular","consented":true,"fresh":true}

Each incident and experience block must have an even number of people.
Allocate once and archive the result before disclosure. The tool uses system
randomness and refuses an existing output file.

    mkdir -p private/logs
    python3 integrations/p24/study.py allocate private

Use the plan's arm and trial ID with the P21 timer. Start at first disclosure
and stop at the 1800 second cap. Keep the timer running through every retry,
including installation, setup and validation. Mark failed attempts when they
occur. If a participant gives up, record unresolved. Retain all assignments
and document attrition. Use the actual opaque trial ID in the filename.

    python3 integrations/p21/session.py native TRIAL private/logs/TRIAL.jsonl

## Participant brief

You have 30 minutes from disclosure. Determine whether the supplied compiler
transition satisfies the product requirement in the incident brief. Return a
decision, a minimal product patch when needed and reproducible validation on
both toolchains. You may preserve the required behavior, migrate under the
specified policy, leave an acceptable program unchanged or report unresolved.
Record unsuccessful attempts. Reaching the time limit is a valid outcome.

Both arms have the same native tools and instructions, including cargo test,
Clippy on both pins, Cargo MIR emission, typed guards and targeted Rust tests.
Only the kit arm has additional access to the P24 capture and comparison
commands. Give both arms equivalent access to installation and documentation.
Charge all setup after disclosure. Do not supply an expected method or call
site unless the registered product requirement itself demands one.

## Independent adjudication

    python3 integrations/p24/study.py blind private

The export contains trial ID, incident and final action only. Review diffs
separately for arm clues. Remove tooling files and environment details without
altering the product patch. Send only the blinded export and anonymized
submissions to the authorized independent scorer. The scorer first freezes
a reference decision and acceptance tests without reading participant
answers, checks both pins, then returns one JSON line per trial in
private/judgments.jsonl.

    {"trial":"TRIAL","expected":"preserve","validated":true}

Lock grades before unblinding. Validation requires the task-specific semantic
postcondition, appropriate negative controls and the required suite.
An unvalidated or incorrect decision incurs the cap. Record any breach of
blinding. The custodian runs the join.

    python3 integrations/p24/study.py score private

Stage totals measure actual recorded time. The primary metric charges
1800 seconds for every unresolved or incorrect outcome. Report both, with
failed attempts and correctness. Analyze matched blocks and uncertainty
separately. The tool checks inventory consistency and balances assignments.
It cannot verify independence, consent or honest time reporting.
