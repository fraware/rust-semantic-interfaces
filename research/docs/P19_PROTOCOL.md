# P19 | Matched native tests

Use P18 for development. Freeze the product before new selection. Search
GitHub for small Rust libraries with historical changes involving unsigned
arithmetic or observable boundary behavior. Prefer named scalar functions
callable inside their own module, ordinary Cargo builds and distinct
mechanisms. Include a stable control where available. Record exclusions
and selection. Use entire checkouts at parent and landed commit, existing
tests on both and no reductions. This is a feasibility study conditional
on a callable interface. Include failed jobs and unresolved cases.

Register the target, inputs, outputs and independently authored native
Rust test before execution. Use the same compiler, build flags, checkout
paths and cached dependencies for both alternatives. Run both test bodies
in temporary checkout copies or restore the module between invocations.
Alternate order and repeat in reverse. Compare test identity, outcomes
and command times. Require a reproducible pre-fix failure and post-fix
pass for repair evidence. Require both passes for a control. Compiler
failures, missing tests and nondeterminism count as unresolved. Retain
misclassifications, unexpected passes and setup time. Score false alerts
on the archived P18 controls separately from downstream binding.

Report measured setup, investigation, repair replay, tests and validation.
Charge all retries. Compare handwritten bytes and elapsed subprocess costs
as engineering proxies. The historical repair is supplied to both arms.
Authoring, investigation and review labor and original fix development
time are unobserved. Keep native CI unless the kit improves coverage or
demonstrates lower end-to-end burden at matched correctness.
