"""Evaluate the frozen candidate with independent native gates and new cases."""
import json
from pathlib import Path
import tempfile
import time
import traceback

from integrations.transfer import evaluate as base

PLAN = Path(__file__).with_name("cases.json")
OUT = Path("p15-evidence").resolve()


class Transfer(base.Row):
    def __init__(self, case, group, floor, scratch):
        super().__init__(case, group, floor, scratch)
        self.before = floor
        self.result["before"] = floor

    def native(self):
        super().native()
        # The preregistered reference may fail to parse or change behavior.
        # Only the manifest repair is being recommended. Check it separately.
        r = self.result
        site = r["original"]["after"]
        r["opportunity"] = bool(
            r["original"]["floor"] and r["original"]["latest"]
            and not r["original"]["before"] and len(site) == 1
            and site[0][:3] == (self.case["lint"], "src/lib.rs", 2)
            and r["reference_floor"]
            and all(s[1:3] == ("src/lib.rs", 2) for s in r["reference_floor"])
            and not r["reference_high"] and r["policy_pass"]
        )

    def autofix(self):
        super().autofix()
        r = self.result
        edited = (self.folder / "automatic.rs").read_bytes()
        r["auto_equals_reference"] = edited == (self.tmp / "edit/src/lib.rs").read_bytes()
        r["auto_tests"] = self.cargo(self.tmp / "automatic", "automatic-tests", base.HIGH, "test")
        if "edited_sha256" in self.report:
            r["same_as_kit"] = base.digest(self.folder / "automatic.rs") == self.report["edited_sha256"]


def main():
    # Use P14's independent patch checker, Cargo event reader and command recorder.
    base.DATA = json.loads(PLAN.read_text())
    base.OUT, base.LOW = OUT, "1.69.0"
    OUT.mkdir()
    (OUT / "cases.json").write_bytes(PLAN.read_bytes())
    for pin, sha in base.DATA["versions"].items():
        p = base.invoke(OUT, pin, OUT, ["rustc", "+" + pin, "-vV"])
        base.require(p.returncode == 0 and "commit-hash: " + sha in p.stdout.decode().splitlines(), pin)
    results = []
    for group in ("primary", "support"):
        for i, case in enumerate(base.DATA["cases"]):
            floor = base.LOW if group == "primary" else case["support"]
            result = dict(group=group, lint=case["lint"], floor=floor)
            try:
                with tempfile.TemporaryDirectory() as tmp:
                    row = Transfer(case, group, floor, Path(tmp))
                    result = row.result
                    steps = [row.native, row.diagnose]
                    if i % 2:
                        steps.reverse()
                    for fn in steps + [row.score, row.autofix]:
                        start = time.monotonic()
                        fn()
                        result[fn.__name__ + "_s"] = round(time.monotonic() - start, 4)
            except Exception as exc:
                traceback.print_exc()
                result["error"] = str(exc)
            print("P15 " + json.dumps(result), flush=True)
            results.append(result)
            (OUT / "results.json").write_text(json.dumps(results, indent=2))
    base.require(len(results) == 8 and all(
        "error" not in r and r.get("valid_patch", True)
        and (r["group"] != "support" or not r["patch"] and not r["reference_floor"])
        for r in results), "unresolved execution, invalid patch or broken control")


if __name__ == "__main__":
    main()
