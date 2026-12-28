# First-exposure evaluation protocol

Status: no participants enrolled, no external grader and no human results. Keep the P27 cases as training material. Everyone with access to this report has seen their outcomes.

## Independent custody

Before enrollment, an independent custodian selects new repositories, pins snapshots and tools, checks availability on equal runners and seals the adjudication rubric with expected decisions and acceptable alternative repairs. Include both intentional changes and accidental gaps. Include negative controls with legitimate normalization. Block by experience and match two participants per case. Require one case per person across all arms. Collect prior exposure before revealing the task. Record disqualifications and incomplete sessions. Freeze sample size and analysis before release.

Use pseudonyms. Run the following in a private directory outside the checkout.

~~~sh
python3 integrations/p27/study.py assign pairs.json > allocation.json
python3 integrations/p27/study.py score allocation.json sessions.json grades.json > results.json
~~~

Pairs are an array of objects with case and people, a two-element array of unique pseudonyms. The key maps opaque session IDs to assignments. Keep it with the custodian. Disclose only the participant's own task. Both arms receive identical initial source, history cutoff, test suites, tooling versions, CPU and wall budget. Provide the native arm the same Kani flags, coverage, Rust tests, scripting capabilities and task description. Allow either arm to automate and reuse evidence. The kit arm receives the frozen integration in addition. Hide the reference answer and subsequent upstream changes. Participants can identify their tools. Only the graders can be blinded to tool assignment.

Start the clock before installation. Record a continuous sequence of non-overlapping intervals, including idle waits, unsuccessful edits and investigation of false alarms. Retain the terminal transcript and original patches in private custody. Stop at submitted decision with validation or at a fixed deadline. Each sessions.json key is the assigned session ID. Its value has first_exposure (Boolean), elapsed_seconds (positive integer) and events (ordered pairs of phase and integer seconds). Phase names are install, configure, investigate, false_alarm, failed_attempt, repair, validate and other. Use one dominant phase per interval. Report parallel machine time separately.

Two independent reviewers receive normalized decisions, proposed changes and validation evidence with names, tool identifiers, durations and assignment concealed. Each checks against the sealed rubric, including preservation of valid behavior and the documented uncertainty policy. Grade a missing decision as unresolved. Record unmasking concerns separately. grades.json maps session ID to two objects with grader pseudonym and grade (correct, incorrect or unresolved). Keep disagreements visible. Score only after both reviews are locked. The script checks structure and totals. Custody, consent, independence, prior exposure and authenticity require outside oversight.

Report assigned denominators, missingness, prior exposure, correct decisions within budget, incorrect decisions, disagreements and unresolved cases for each arm. Report paired time differences for jointly correct cases alongside the full denominators and a sensitivity analysis charging the deadline for failures. Count every attempted integration. Separate machine cost from human elapsed time. Do not infer a saving from parser latency or a comparison restricted to fast successes.
