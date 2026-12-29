# Release criteria

Each row describes evidence needed to declare a milestone complete.
Development on a later row does not imply publication of an earlier one.

| Version | Evidence |
| --- | --- |
| 0.1.0 | Reviewed public contents and history, tagged installation, matching source and binary rebuilds. |
| 0.2.0 | First-time users complete a real comparison and interpret the outcome within five minutes. Record toolchain download time separately. |
| 0.3.0 | Cargo, Clippy and rustc adapters each pass positive, negative and unavailable-input controls. |
| 0.4.0 | A separate project runs the reusable Action and receives a decision-level report on a pull request. |
| 0.5.0 | 25 upstream-documented regressions with affected and fixed revisions, justified expectations and redistribution records. Intentional stabilizations belong in controls. |
| 0.6.0 | Five real project studies with replayable evidence, baseline comparisons and limitations. |
| 0.7.0 | Automatically proposed contracts reviewed against independent expectations. Keep observed baselines separately labelled. |
| 0.8.0 | Freeze adapters and scoring before opening held-out migrations. Report misses, false alarms, coverage gaps and maintenance cost against conventional checks. |
| 0.9.0 | External reproduction and published compatibility commitments for supported schemas and CLI behavior. |
| 1.0.0 | Stable interfaces, tested upgrades and documented recurring use by external maintainers. |
