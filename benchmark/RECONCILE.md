# Comparing independent runner logs

The [five-client protocol](PROSPECTIVE.md) and [matched comparison](COVERAGE.md)
remain separate. No candidate observations are included here. Keep the two
full text job logs from each workflow, their URLs, runner identities and
completion statuses. Independently check the official release commits,
workflow checkout and runner provenance first. Use the plain text job logs
with GitHub timestamps or untimestamped stdout including the checkout SHA.

```bash
python3 benchmark/reconcile.py migration first.log second.log
python3 benchmark/reconcile.py coverage first-coverage.log second-coverage.log
```

[reconcile.py](reconcile.py) checks for the registered checkout line, refuses
duplicate measurements, checks compiler identity consistency, and compares
the ordered client results while excluding command duration. The same file
cannot supply both inputs. Verify job identities separately. Two copies of a
log would provide identical measurements without independent execution.

Inspect each runner separately. A missing or blocked observation and any
conflict yield exit 1. A matching behavioral event may produce exit 0.
Agreement is distinct from a passing client. Where the candidate is missing,
retain the incomplete comparison and investigate before reporting. Never
combine the two cohorts into one numerator or silently omit failures.

For a historical rehearsal only, pass `--historical` with two combined
migration job logs. This selects 1.80.0 and 1.101.0 and skips the prospective
checkout check. We compared the records from
[run 52630282695](https://github.com/fraware/rust-semantic-interfaces/actions/runs/52630282695)
and [run 52630556177](https://github.com/fraware/rust-semantic-interfaces/actions/runs/52630556177).
All five paired migration records and three paired coverage records matched
without missing data. This tests the reader on existing results only.
