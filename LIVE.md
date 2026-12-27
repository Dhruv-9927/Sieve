# Live round

Run `python sieve.py judge --data-dir ./private --browser` after the browser setup in the README. Start `python sieve.py serve` and open the dashboard. The standard session enforces small-count and complement checks. The separate attack fixture enables strict history automatically.

## Walkthrough

1. Open Overview and explain the raw CSV and SQL membership comparison. Show why the first prescription matters and why a lab on the same day fails.
2. In Research explorer run the study, then click Compare primary HbA1c thresholds. Opening the explorer alone makes no sensitivity request. Try an independent drug question by clearing diagnosis and lab, setting minimum age to 0 and selecting lisinopril. The chart must not change this answer.
3. In Data quality show reconciliation. Exact rule totals are in the operator report under the local state directory. Do not share the state directory.
4. In Assurance lab run safety tests. Expand Invalid Date, Unsupported Unit and Unknown Patient. Explain that paired queries are tested in an isolated strict session. Show the canary scan and the positive control.
5. In Research receipts export the approved study definition. It contains no patient rows.

## Questions to rehearse

- **Why does age use the first start?** A later adult prescription must not override an earlier pediatric one. Missing medication codes are flagged when the ingredient is still recognizable.
- **Can a diagnosis occur later?** Yes, on any valid date. Age at diagnosis checks for a qualifying diagnosis event in the requested age band.
- **Why are some counts withheld?** The release must leave no small nonempty complement. Strict mode additionally checks all saved intersections.
- **Where would you change a rule?** Edit policy.py for the minimum, research.py for threshold choices and normalize.py for a unit conversion or ingredient rule. Test changes, rebuild after data transformations and restart the service.
- **What did you add?** The canary leak test borrows the idea of planting a recognizable marker to detect accidental exposure. A copy of the inputs receives fabricated identifiers. The scanner checks for them in the outputs and separately checks that a qualifying addition changed the internal answer by one.

