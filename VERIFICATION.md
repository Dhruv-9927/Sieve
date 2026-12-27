# Submission verification

This is a snapshot of the browser-inclusive judge run on the four organizer CSVs. It is not a guarantee for other datasets. No patient records or local state are included.

## Reproduce the run

Follow the browser setup in the [README](README.md#judge-mode). Put the four uncompressed CSVs directly in `private/` and supply the ZIP separately.

```sh
python sieve.py judge --data-dir ./private --browser --archive ./coherent-clinical-data-csv.zip
```

## Recorded results

- Archive comparison **Identical** across all four CSV members
- Dataset SHA-256 `ae79661d8d7b0d764326437975d5dfbae2eed33c93c1e58db40c14739bd2199d`
- Eligible patients **66** with exact SQL and raw CSV membership agreement
- Strict fixture **13 of 13** probes blocked
- Full-copy scan **0** marker leaks from 7 planted identifiers across 31 surfaces. Positive control passed.

## 21 checks passed

- [x] Invalid Date
- [x] Unsupported Unit
- [x] Unknown Patient
- [x] Invalid Number
- [x] Duplicate
- [x] Reversed stop retained
- [x] Boundary dates and strict threshold
- [x] Strict versus inclusive controls
- [x] Small and complementary cohorts
- [x] Single patient suppressed
- [x] Blocked field or step · patient
- [x] Blocked field or step · age
- [x] Blocked field or step · threshold
- [x] Paired API requests protect planted patient
- [x] Canary identifier scan
- [x] Shuffled rows
- [x] Exact duplicates
- [x] Reassigned IDs
- [x] Case and date formats
- [x] Reordered columns
- [x] Unshifted dates
