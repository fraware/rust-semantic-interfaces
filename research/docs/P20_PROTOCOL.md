# P20 | Registered method resolution

Develop on P19 and a deliberate unsigned method collision. Freeze the
detector before downstream selection. Use stable rustc text MIR as an
experimental observation. It has no assumed cross-version format contract.
Limit inference to a named, single-call function with explicit expected
trait and stdout. Fail closed on ambiguity. Record failures separately
from compilable redirections and from changed values. Propose only a
single call-site qualification, checking original and edited source on
both releases. Never apply it to a user's checkout.

Search GitHub histories for unrelated downstream reports of standard
library methods shadowing extension traits. Include integer and file
methods where possible. Pin source URLs and record which examples
are reconstructions. Include unchanged trait dispatch, an unrelated
compile failure, an incorrect expectation and both equal and different
outputs after successful redirection. Register expectations in advance.

For each standalone probe run ordinary rustc JSON diagnostics independently.
Compare success and failures, lint levels, recommended qualifications and
actual target evidence. Check each emitted patch in a clean tree, verify
its exact extent independently, run both toolchains and observe the
original trait through a runtime marker independent of MIR. Use a changed
marker or invalid patch as a negative check. Preserve failed attempts.
Report measured command costs, remaining registration and review steps
and explicit manual edits avoided in the probes. Human investigation,
general incidence and end-to-end labor savings are unmeasured.
