# Sieve live round

## Two ways to demo

**No installation.** Download [Sieve-offline.html](Sieve-offline.html) from the repository using Download raw file. Open the downloaded file in a normal browser. It contains a small topic classifier and approved answers from the recorded study. It needs no account, key, connection, database, server or model download. It is an interactive study guide, not a way to compute new results. The standalone model never sends questions to a service. Recreate the snapshot with `python portable.py` after a verified run.

**Live research.** Run the README setup in advance, open Research explorer and run the primary study. The answer on the reviewed four files is 66. Change the threshold to 6% to demonstrate a custom query. Restore the primary cohort. In Simulation lab, click Try a same-day result to demonstrate exclusion. Show the synthetic stream separately. In Assurance lab, run the checks and expand Invalid Date, Unsupported Unit and Unknown Patient. Export the certificate and checkpoint. Show the short demo if time is limited.

## Questions to practice

- Why 18 at first treatment? The engine finds the minimum start before applying the age criterion. A later adult prescription cannot repair an earlier pediatric start.
- Why are blank medication codes kept? The challenge defines treatment by ingredient. A recognizable metformin label is sufficient with a valid start and a known person.
- What if diagnosis comes later? It can be on any valid day. Events predating birth are invalid. Age at diagnosis means at least one matching diagnosis event in the specified range.
- What if two queries overlap? A candidate release splits existing privacy cells, even when file formatting changes but tokens remain the same. Suppression can hide an intermediate count even if the final result can be shown.
- Where do I make a small change? Edit policy.py for the minimum, research.py for allowed thresholds or normalize.py for an ingredient rule. Run tests and restart the server. Rebuild the dataset after normalization changes. Existing receipts are scoped to the policy minimum and dataset version.
- What does the model predict? It forecasts simulated next-hour laboratory workload. It does not predict disease or individual risk.

## Assistant and optional model integration

The default assistant trains a small multinomial Naive Bayes router on the bundled topic lexicon. It selects from study summaries, quality, privacy, verification, dates and help. Replies are assembled locally from approved sources. The explorer handles new questions. Unsupported prompts may match the wrong topic. This is not a general-purpose language model.

To connect an optional compatible chat-completions endpoint, set SIEVE_MODEL_URL to its full HTTPS URL or loopback HTTP URL and SIEVE_MODEL to its model name before starting Sieve. The endpoint must support keyless access or have a separately managed gateway. Only deduplicated words from the topic vocabulary are sent. The response must be an allowed topic. Failures fall back to local classification. External hosting is not required or provisioned. Keep the variables unset in offline demos.

## Synthetic hospital adapter

Only use fabricated data. Open Simulation lab and select Hospital feed & predictions. The browser subscribes to GET /api/simulation/events via server-sent events. A separate synthetic event producer can POST the following JSON to /api/simulation/hospital while that view is open.

```json
{
  "simulation":"SIEVE-SYNTHETIC",
  "observation":{
    "resourceType":"Observation",
    "status":"final",
    "code":{"coding":[{"system":"http://loinc.org","code":"4548-4"}]},
    "valueQuantity":{"value":6.2,"unit":"%"}
  }
}
```

Only this bounded FHIR-style subset is supported. Patient identifiers, subjects, names, arbitrary free text and additional fields are disallowed. This is a local simulation contract with no production hospital credentials or clinical writeback. A manually injected event does not modify the operational replay or study. The workload replay is generated separately. The model uses the preceding 336 fictional hourly buckets, circular time-of-day coordinates and prior volume to find nine neighbors. It reports rolling next-step error over 48 simulated hours alongside persistence. The performance is specific to this simulation.

## Reviewer checklist

The one-page design and AI log cover the challenge. The public repo includes the short captioned walkthrough and synthetic fixtures created in code. Keep the private input folder and the entire state directory out of submissions. Use [the optional cloud witness](infra/README.md) only with an authorized account. It is unnecessary for the challenge.
