# Release policy

The operator controls the synthetic input folder, local state and secret. Researchers use the aggregate API. Run one local server process. Do not expose it to the internet. This prototype provides no authentication or clinical production guarantees.

## Always on

Both modes refuse counts below 10, including zero. They withhold a nonempty complement smaller than 10 relative to the full population or the immediately preceding cohort step. For example, a filter that selects 495 of a parent group of 500 would reveal five people by subtraction. The API returns a null count when it suppresses an answer. The catalog checks population complements, approved terms and minimum support. Ages, lab thresholds and follow-up windows use fixed choices.

## Standard and strict modes

Standard mode is intended for independent questions in the live round. It stores released receipts but does not use earlier requests to restrict later questions. A sensitivity chart is fetched only after an explicit click. Within that one chart a temporary guard checks the proposed bars together. The guard is discarded afterward. A previous independent query could still help infer a small group in standard mode.

Start the operator-controlled service with `python sieve.py serve --strict` for persistent history checks. Researchers cannot switch modes via a request. Each release partitions the population into people inside and outside the result. For each subsequent result, split every existing cell again. If any nonempty piece would fall below ten, suppress the release. Strict charts participate in this history. Strict history survives restarts and changes to file order when the pseudonymous population stays the same. Standard receipts are kept separately. The dashboard always recalculates the primary release when the service starts. Receipts are scoped to the build timestamp as well as the input fingerprint, pipeline version and minimum. Older receipts stay archived locally. Rebuilding does not reset the strict partitions for an unchanged population. The isolated attack demo always uses strict mode, regardless of the server setting.

Changing modes, populations or installations does not compose safely across boundaries. For sensitive deployments enforce strict mode consistently, coordinate all releases across versions, authenticate users and apply governance and formal disclosure review. These controls do not imply differential privacy.

## Local and public data

The pipeline keeps validated research fields, replaces join keys with keyed HMAC tokens and shifts one patient's dates together after computing event ages. Pseudonymous events remain sensitive. The restricted ledger records source, ordinal and reason. Unusable units are quarantined. Exact rule counts are in the local operator report. It uses owner-only permissions on POSIX and a restricted directory ACL on Windows. Only the built frontend directory is mounted. The API and exported certificate use masked summaries.

The canary audit plants markers in an isolated copy and scans the database, operator reports, captured output, error and API responses. The browser option adds rendered pages, console messages, downloads and print text. A passing scan covers those markers and paths only. It cannot certify arbitrary data or all logging systems.

