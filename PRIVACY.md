# Release policy

Sieve assumes a trusted local operator and a researcher who sees only the aggregate UI and API. The operator owns the synthetic inputs, database, private history, local key and ledger. Never publish these paths. Restrict filesystem access to the operator. The app has no authentication boundary against other users on the same machine.

## Data minimization

The pipeline projects only required research fields. Identifiers become deterministic HMAC-SHA256 tokens with a locally generated key. The same installation retains the same patient joins after a rebuild. Dates receive one keyed offset per patient across all tables. Event ages are derived before shifting. This preserves temporal ordering and reduces direct date exposure. Tokens and precise shifted events are still sensitive. A lost key changes linkage. Do not commit it or copy the workspace to a public location.

The research UI and API expose no patient list, unrestricted SQL, raw error bodies, source ordinals or membership tokens. Catalog entries require sufficient distinct patients and a safe complement. Only reviewed ingredients, constrained codes, approved categories and known units appear. Raw free text is omitted. Receipts include query parameters, allowed counts, time, pipeline version and dataset fingerprint. The rule report describes row operations rather than releasing arbitrary patient breakdowns.

## Why suppression has to compose

A count of 495 can reveal five excluded people when a group of 500 was already published. The service refuses results below 10, including zero, and checks nonempty parent complements. It also stores a partition of the entire population induced by all previous releases. For a proposed result, split every current cell into matching and nonmatching patients. Reject the release if any nonempty new cell has fewer than 10 members. Otherwise persist the refined partition. Repeated results do not create smaller cells.

Funnel counts and sensitivity points use the same guard. A safe final answer can coexist with a withheld intermediate stage. Missing chart marks must never be read as zeros. Released queries share a history across browser tabs and restarts for the same set of patient tokens and installation, including equivalent reordered datasets. Fixed age bands, lab thresholds and follow-up windows constrain the number of neighboring questions. History writes are serialized within one application process. Run a single worker.

## Residual risks

This is a conservative deterministic rule, not a differential privacy guarantee. It can suppress safe queries. Suppression decisions, rare catalog terms, operational metadata, auxiliary knowledge, multiple installations, collusion or comparisons across dataset versions can still reveal information. A production platform would need authenticated workspaces, shared cross-version disclosure review, rate limits, query budgets, protected audit storage, independent key management and assessment of formally private release mechanisms. A separate deployment must not be used to reset restrictions.

The tests check known markers and predefined synthetic scenarios. A passing scan establishes that those exact markers did not appear on the inspected surfaces. It does not certify arbitrary malformed files, transformed identifiers or all browser and system logs. The input contract assumes synthetic clinical columns carry clinical data. Unknown brand-only medication names and unfamiliar measurement semantics require review.

## Simulation and audit boundaries

The patient dashboard is an isolated fictional timeline with user-editable synthetic values. Neither it nor the mock hospital stream can select a member of the research dataset. The assistant defaults to local classification. The optional outbound integration only sends approved topic tokens. Do not enter personal information. The optional browser scan covers rendered HTML, console events, exported receipts and print text on tested paths. It also checks transformed markers and a positive scanner control.

The single-writer blockchain uses SQLite transactions, keyed commitments to protected outcomes, signed block headers and linked digests. It records research executions through the query endpoint, safety button runs and dataset certificates. It is not a complete HTTP log. Verify the head against a separately saved checkpoint for truncation detection. No distributed trust, production credentials or network deployment are implied.
