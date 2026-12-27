# How Sieve produces a count

```mermaid
flowchart LR
  A[Four CSVs] --> B[Validate and deduplicate]
  B --> C[Private rejection ledger]
  B --> D[Normalize and pseudonymize]
  D --> E[DuckDB]
  E --> F[SQL study membership]
  A --> G[Independent CSV study membership]
  F --> H{Exact match?}
  G --> H
  H -->|No| I[Stop publication]
  H -->|Yes| J[Publish local store]
  J --> K[Approved query filters]
  K --> L[Suppression policy]
  L --> M[Aggregate or withheld]
```

The comparison validates the primary study. Custom questions use SQL only. Raw CSVs, the key, pseudonymous records and the operator ledger stay outside the public API.

## Follow a record

1. **Input** · `source_csv.py` and `pipeline.py` check structure and attach source ordinals. Patient selection prefers a usable birth date and stops on conflicting valid dates. A malformed record goes to the ledger.
2. **Events** · `pipeline.py` checks duplicate status, patient linkage, dates, codes and measurements. Only surviving numeric rows vote for a normalized unit per code. Ties use lexical order. An incompatible unit gets a recorded reason.
3. **Medication** · `normalize.py` splits combination descriptions. `vocabulary.py` controls approved names. A partly recognized combination retains the known ingredients and flags ambiguity. A wholly unmapped drug is rejected. Review the original via the private source ordinal, never the public catalog.
4. **Storage** · The patients table holds pseudonymous keys. Conditions, medications and observations join on those keys. Event ages are computed before date shifting. A patient's shift preserves order and intervals.
5. **Verification** · `raw.py` reads the original CSVs separately. A disagreement in even one patient stops publication, including when totals agree.
6. **Release** · `api.py` validates catalog membership. `research.py` builds patient sets and checks the final count before intermediate counts. `policy.py` sets the minimum. Strict mode also checks earlier releases. See [privacy limits](PRIVACY.md).

## Make a small change on the call

For a new approved time window, add the requested day count to WINDOWS in `options.py`. Keep 0 for no limit. Add a test in `test_options.py` for the new value and a rejected neighbor. Run `python -m pytest -q test_options.py test_guard.py`, restart the server and refresh the explorer. The API and UI read the same catalog. This change requires no new ingestion.

For a new laboratory cutoff, edit only the relevant BY_LAB entry. Confirm the unit on the current folder. For new drug mappings, add a regression case in `test_combinations.py`, update the vocabulary and rerun ingestion before serving. Keep arbitrary labels out of the public interface.

[Live questions](LIVE.md) · [Setup and evaluation](README.md)
