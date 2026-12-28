# Sieve
A local clinical research workspace for the Dumroo healthcare challenge. The primary query found **66 distinct patients** in the four MITRE Coherent files. An independent streaming CSV reader and DuckDB agreed on the exact patient set.

[Read the project proposal](Sieve-proposal.pdf) · [Watch the narrated demo with captions](Sieve-demo.mp4) · [Read the one-page design and AI log](Sieve-design.pdf) · [Inspect the privacy policy](PRIVACY.md)

The 1 minute 58 second demo uses locally synthesized narration (Piper, Lessac) and embedded captions. No voice software or API key is needed for playback.

[Full narrated walkthrough (6:15)](Sieve-walkthrough.mp4) · [Download subtitles](Sieve-walkthrough.srt)

The extended tour covers all eight pages, including first versus any diagnosis, a withheld query, both privacy modes, the two canary scans and a printable receipt. The video includes chapter markers and uses the same local Piper voice as the short demo.

| Start | Feature |
|---|---|
| 0:00 | Overview and study result |
| 0:31 | Local setup, verification and date shifting |
| 0:54 | Research explorer and sensitivity chart |
| 1:36 | Custom queries and suppression |
| 3:01 | Data quality and normalization |
| 3:48 | Standard and strict privacy |
| 4:25 | Assurance lab, bad inputs, canaries and invariants |
| 5:33 | Activity and reopening a result |
| 5:39 | Research receipts and exports |
| 5:55 | Settings and compact tables |
| 6:08 | Study recap |

![Sieve clinical research overview](overview.png)

[Architecture and code guide](ARCHITECTURE.md) · [Live-round guide](LIVE.md) · [Continuous verification](ci/README.md)

## Run the pipeline

Use a clean virtual environment with Python 3.12 or newer. Tested on 3.12 and 3.14. On Windows activate with `.venv\Scripts\Activate.ps1`. On macOS or Linux use `source .venv/bin/activate`.

```sh
python -m venv .venv
# Activate the environment first
python -m pip install -r requirements.txt
```

Supply a folder containing patients.csv, conditions.csv, medications.csv and observations.csv. If you need the original synthetic files, `python fetch_data.py` retrieves only those four files to `private/` and verifies their checksums. This optional downloader is independent of the pipeline. No checksum, row count or patient list is required for other input folders.

**One command after setup**

```sh
python sieve.py run --data-dir ./private
```

Replace ./private with any compatible synthetic folder. The CLI prints a protected JSON summary. An incompatible schema or membership mismatch stops publication. Run from the repository root. Use `--home PATH` consistently across commands to change the local state directory. Stop the server before replacing a build.

## Open the dashboard

Use Node 22.12 or newer. Build the UI once and serve on [localhost port 8787](http://127.0.0.1:8787/).

```sh
npm ci
npm test
npm run build
python sieve.py serve
```

The exploration form supports diagnosis, ingredient, lab, age anchor, threshold and day window. Clear a criterion with **No filter**. Only the primary result has independent membership verification.

The comparison chart loads only when requested. Standard mode always suppresses counts below ten and small nonempty complements. Its chart does not change the history for later queries. For persistent cross-query checks use `python sieve.py serve --strict`. The attack demo always runs in an isolated strict session.

### CSV handling and exact counts

Empty records are ignored and counted separately. Truncated and overwide records receive ledger entries with their original CSV record ordinal. Mixed line endings are normalized. Missing files, unsafe schemas, invalid encoding and unrecoverable CSV quoting stop publication. Diagnostics identify the file and problem without printing patient values.

Operators can inspect `.sieve/operator/<dataset SHA-256>.json` after a run. The report contains exact input, accepted, duplicate, rejected and rule counts. Overlapping rule counts need not sum to the total. The researcher dashboard still masks small operational counts. Keep this directory private.

### Docker option

With the four files in ./private, run `docker compose up --build` and open [localhost port 8788](http://127.0.0.1:8788/). The container ingests on startup, runs the fixture suite and uses a named volume. Set SIEVE_DATA to another absolute folder if needed. The mount is read-only. Stop with `docker compose stop`.

## Judge mode

[View the archive-verified submission run](VERIFICATION.md) with the full checklist and reproduction command.

After setup run `python sieve.py judge --data-dir ./private` to rebuild, check SQL against raw membership, exercise synthetic inputs, scan a planted full copy, run six transformations and produce a certificate in .sieve. Allow several minutes. Run `python sieve.py serve` afterward and open Assurance lab. A new run invalidates the earlier certificate until reevaluation.

For the browser-inclusive version first run `npm ci`, `npm run build`, `python -m pip install playwright pymupdf` and `python -m playwright install chromium --only-shell`. Then run `python sieve.py judge --data-dir ./private --browser`. Add `--archive PATH_TO_ORGANIZER_ZIP` to compare all four members without extracting. A mismatch stops publication. Without an archive the comparison remains unverified.

## Reproduce the checks

```sh
python -m pytest -q
python sieve.py test-safety
python sieve.py canary --data-dir ./private
python sieve.py invariants --data-dir ./private
```

Run the last two against the same folder as the latest successful build. They use temporary copies and require additional disk space. Refresh Assurance lab to see the results. The live safety button reruns the isolated fixture suite. For the full checks in Docker use `docker compose exec sieve python sieve.py canary --data-dir /input` and similarly for invariants.

| Check | Evidence on the supplied layout |
|---|---|
| Independent calculation | Same members across SQL and streaming Python |
| Full-copy canary | Seven markers, 31 scanned surfaces with the browser option, zero matches. Adding one eligible patient increased the internal result by one |
| Privacy probes | 13 of 13 tested disclosures blocked in synthetic fixtures |
| Unchanged answers | Row shuffle, exact duplicates, consistent ID replacement, drug case and date formats, column reorder, unshifted dates |
| Bad records | Invalid date, wrong unit, unknown reference, invalid number, duplicate and reversed stop |

For the optional browser smoke test, start the local server, install Playwright with `python -m pip install playwright`, then run `python -m playwright install chromium --only-shell` and `python browser_check.py`. It exercises navigation and downloads at 1440 and 390 pixels and records approved test queries in local history.

## How the answer is built

1. Load every field as text. Fingerprint complete source rows so distinct encounters on a day remain separate. Reject invalid birth dates before choosing a patient row per ID. Prefer a usable death date, then use the row fingerprint to break ties. Conflicting valid birth days stop publication. Keep missing optional stops. Flag reversed stops and retain their starts.
2. Parse the original calendar day before any timezone conversion. Compute completed years on each event before applying one consistent patient-specific shift to all dates. A leap-day birthday advances on March 1 in a non-leap year.
3. Extract generic ingredients across prescriptions, handle known brand-only labels and find metformin as a case-insensitive word in combinations. Use each patient's earliest valid metformin start. Map sitagliptin phosphate to sitagliptin and recognize [Janumet](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=b55ee3d9-7f0b-4dd9-9213-fbc69f09f567) and [Janumet XR](https://www.dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=64beb3d2-3aeb-4cd5-ba11-dacf6c9a5b50) as both ingredients. Unreviewed brands still require review. Require age at least 18 on that date.
4. Accept diabetes code 44054006 at any valid date. Require a numeric HbA1c observation with code 4548-4, in percent, strictly above 5.7 on a later calendar day. Count each patient once.
5. Standardize all quantitative tests. Use fixed-point decimals for measurements (12 integer and 24 fractional digits), conversion factors and SQL thresholds. DuckDB rounds excess fractional digits. An independent decimal check stops publication on any primary membership disagreement. Harmonize enzyme activity labels and convert g/L to g/dL for 10834-0. Select the most frequent normalized unit using only unique, valid numeric observations from known patients. Break ties lexically and quarantine incompatible alternatives. Approved categorical values are preserved, while other non-numeric events retain metadata only. Do not infer missing body surface area to combine indexed and unindexed kidney filtration rates.
6. Compare exact membership against raw.py before atomically publishing. Every removal is attributable by file, input ordinal and reason in the restricted ledger. Counts below are operational row totals.

| File | Input | Retained | Duplicates | Rejected |
|---|---:|---:|---:|---:|
| Patients | 3,539 | 3,539 | 0 | 0 |
| Conditions | 35,874 | 35,874 | 0 | 0 |
| Medications | 371,210 | 371,210 | 0 | 0 |
| Observations | 1,480,409 | 1,464,520 | 1,249 | 14,640 |

All 70 reversed medication stop dates were flagged. The 14,640 incompatible observations are unindexed filtration rates. The quality report includes additional overlapping transformation counts.

## API and code map

POST /api/query with `{}` runs the primary query. GET /api/research/primary also returns the primary result. Nonempty POST objects at /api/research/query or /api/query use explicit filters with no inherited study criteria. Use `{"diagnosis":"44054006"}` for diagnosis alone, `{"drug":"metformin"}` for drug alone, or `{"lab":"4548-4","operator":">","threshold":5.7}` for lab alone. For an approved category, send the lab code and category instead of a threshold. Equivalent expanded examples follow. For a diagnosis-only count use `{"drug":"","lab":"","age":0,"timing":"any","diagnosis":"44054006"}`. For medication alone use `{"drug":"metformin","diagnosis":"","lab":"","age":0,"timing":"any"}`. Read allowed options from GET /api/catalog. Withheld responses have a null count. Age 0 disables the lower bound, 120 disables the upper bound and window 0 means no day limit.

- **pipeline.py, normalize.py, raw.py** handle ingestion, normalization and independent verification.
- **research.py, api.py** implement typed filters, bounded SQL, release policy and receipts.
- **assurance.py, canary.py** contain the isolated fixtures and full-copy checks.
- **main.tsx, workspace.tsx, panels.tsx, terms.tsx** implement the interface.
- **sieve.py** provides the CLI. The one-page PDF includes AI usage, design rationale and limitations.

## Source and scope

The [MITRE Coherent Data Set](https://registry.opendata.aws/synthea-coherent-data/) is synthetic, © 2021 The MITRE Corporation, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The four source objects come from the public AWS directory linked by the brief. All four CSVs matched the corresponding members in the supplied organizer ZIP by size and SHA-256. Reproduce the check with the judge command above and `--archive path/to/coherent-clinical-data-csv.zip`. Sieve transforms the files locally. Original files, derived databases, logs, keys and private history are excluded from the repository.

For the synthetic hackathon only. Do not use real patient data or expose this local service to the internet.
