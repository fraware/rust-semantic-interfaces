"""Verify the explicit axiom audit for each named theorem."""
import re
import sys
from pathlib import Path

expected = {
    "factors_iff_fiberConstant", "collision_precludes_exact_readout",
    "conservative_eq_iff", "conservative_preserves_positive",
    "unavailable_negative_changes_decision", "fallback_exact",
    "empty_unavailable_collision", "run_eq_of_trace_agreement",
    "lazy_le_eager_iff", "full_scan_extra_cost",
}
allowed = {"propext", "Classical.choice", "Quot.sound"}
found = {}
for line in Path(sys.argv[1]).read_text().splitlines():
    m = re.fullmatch(r"'SemanticInterfaces\.(\w+)' (?:depends on axioms: \[(.*?)\]|does not depend on any axioms)", line.strip())
    if not m:
        continue
    name, raw = m.groups()
    assert name not in found, name
    found[name] = {a.strip() for a in raw.split(",")} if raw else set()
assert set(found) == expected, (expected - set(found), set(found) - expected)
for name, axioms in sorted(found.items()):
    assert axioms <= allowed, (name, axioms)
    print(f"{name}: {', '.join(sorted(axioms)) or 'none'}")
print(f"{len(found)} named theorems; no nonstandard axioms in audited closure")
