import { useState, useEffect } from "react";
import {
  Check,
  LockKeyhole,
  Play,
  Download,
  Printer,
  ArrowRight,
  ShieldCheck,
  AlertTriangle,
} from "lucide-react";
import { Title, api, fmt, when, exportFile, pages, Sources } from "./main";

function List({ items }: any) {
  return items.map(([name, detail]: any) => (
    <article key={name}>
      <div>
        <strong>{name}</strong>
        <p>{detail}</p>
      </div>
    </article>
  ));
}
import { Evidence, Quality } from "./evidence";
function Checks({ rows }: any) {
  return rows?.length ? (
    rows.map(
      ({
        label,
        passed,
        rule,
        example,
        expected,
        actual,
        validationMicros,
      }: any) =>
        rule ? (
          <details className="check" key={rule}>
            <summary>
              {label} · {passed ? "Passed" : "Review"}
            </summary>
            <p>
              {rule} · Synthetic input {example}
            </p>
            <p>Expected action · {expected}</p>
            <p>Observed · {actual} matching ledger entries. Expected 1.</p>
            <small>
              Assertion time {validationMicros} µs · Excludes shared ingestion
            </small>
          </details>
        ) : (
          <article className="check" key={label}>
            <strong>{label}</strong>
            <span className={passed ? "ok ml-auto" : "ml-auto text-red-700"}>
              {passed ? <Check /> : <AlertTriangle />}
              {passed ? "Passed" : "Review"}
            </span>
          </article>
        ),
    )
  ) : (
    <p>No results yet. Run the corresponding checks locally.</p>
  );
}
const descriptions = [
  "",
  "",
  "Reconcile source records and inspect normalization decisions.",
  "Review what researchers can access and test the release policy.",
  "Test the pipeline with isolated synthetic records.",
  "Reproduce an approved result from its exact query definition.",
  "Review released queries in this dataset version.",
  "Local workspace and display preferences.",
];
export function Panels({ page, meta, go, receiptId }: any) {
  const [audit, set] = useState<any>({}),
    [tests, testsSet] = useState([]),
    [busy, wait] = useState(false),
    [error, fail] = useState(""),
    [receipts, load] = useState<any[]>([]),
    [selected, choose] = useState(0),
    [response, show] = useState(""),
    [dense, compact] = useState(localStorage.dense === "true");
  useEffect(() => {
    Promise.all([api("assurance"), api("impact"), api("receipts")])
      .then(([a, t, r]) => {
        set(a);
        testsSet(t);
        load(r);
        choose(
          Math.max(
            0,
            r.findIndex((v: any) => v.id === receiptId),
          ),
        );
      })
      .catch(() => fail("Could not load workspace records."));
  }, []);
  async function run() {
    wait(true);
    fail("");
    try {
      set(await api("assurance", {}));
    } catch {
      fail("Audit unavailable. Review the local test environment.");
    } finally {
      wait(false);
    }
  }
  const r = receipts[selected];
  const button = (
    <button className="primary" onClick={run} disabled={busy}>
      <Play />
      {busy ? "Testing…" : "Run safety tests"}
    </button>
  );
  return (
    <>
      <Title name={pages[page]} desc={descriptions[page]}>
        {page === 3 ? (
          <div className="policy-mode">
            <ShieldCheck />
            <div>
              <strong>{meta.strict ? "Strict" : "Standard"} privacy</strong>
              <small>History checks {meta.strict ? "on" : "off"}</small>
            </div>
          </div>
        ) : page === 4 ? (
          button
        ) : page === 2 ? (
          <button onClick={() => exportFile(meta)}>
            <Download />
            Export summary
          </button>
        ) : null}
      </Title>
      {error && <p role="alert">{error}</p>}
      {page === 2 && (
        <>
          <Sources meta={meta} full />
          <Quality meta={meta} />
          <div className="split">
            <section className="rule-book">
              <h2>Rule impact</h2>
              {Object.entries(meta.files).map(([name, f]: any) => (
                <details key={name} open={name === "observations"}>
                  <summary className="capitalize">
                    {name}
                    <small>
                      {fmt(f.accepted)} rows retained · {fmt(f.rejected)}{" "}
                      rejected
                    </small>
                  </summary>
                  {Object.entries({ ...f.profile, ...f.rules }).map(
                    ([k, v]) => (
                      <article key={k}>
                        <span className="capitalize">{k}</span>
                        <b className="ml-auto">{fmt(v)}</b>
                      </article>
                    ),
                  )}
                </details>
              ))}
            </section>
            <section>
              <h2>Result invariance</h2>
              <Checks rows={tests} />
              <p>
                Each check reruns the cohort on a transformed copy of the input.
                Reassigned IDs compare counts. The other checks compare
                membership.
              </p>
            </section>
          </div>
          <section>
            <h2>Impact of changing a rule</h2>
            <p>
              Isolated synthetic fixture. All patients meet the age, diagnosis
              and medication criteria. Only the lab rules change.
            </p>
            {audit.variations?.map(({ label, count }: any) => (
              <article className="check" key={label}>
                <strong>{label}</strong>
                <span className="ml-auto">{count} patients</span>
              </article>
            )) || (
              <button className="wide" onClick={run} disabled={busy}>
                Calculate synthetic comparison
              </button>
            )}
          </section>
          <section>
            <h2>Normalization decisions</h2>
            <List
              items={[
                [
                  "Calendar dates",
                  "Keep the written calendar day. Calculate age at each event before shifting. Keep valid starts even when a stop precedes them.",
                ],
                [
                  "Medication ingredients",
                  "Split combinations and remove strength, delivery form and brand annotations. Match metformin independently of casing.",
                ],
                [
                  "Lab units",
                  "Use a single canonical unit per numeric test. Convert compatible mass concentrations. Quarantine incompatible units, including unindexed filtration rates.",
                ],
                [
                  "Missing values and repeats",
                  "Keep blank optional stops. Reject missing required clinical values and unmatched references. Retain one copy of each exact repeat.",
                ],
              ]}
            />
          </section>
        </>
      )}
      {page === 3 && (
        <div className="split">
          <section className="policy">
            <h2>
              Release controls <ShieldCheck />
            </h2>
            <List
              items={[
                [
                  "Aggregate access",
                  "The API returns approved counts. Names, IDs, addresses, free text and patient rows stay outside researcher responses.",
                ],
                [
                  "Minimum group size · " + meta.minimum + "",
                  "Withhold groups and nonempty complements below " +
                    meta.minimum +
                    ".",
                ],
                [
                  "Related queries",
                  meta.strict
                    ? "Strict mode is on. Releases are checked against prior groups."
                    : "Standard mode protects counts and complements. Persistent history checks are off. The isolated attack demo runs in strict mode.",
                ],
                [
                  "Fixed intervals",
                  "Only predefined ages, lab thresholds and date windows are available.",
                ],
                [
                  "Date protection",
                  meta.shifted
                    ? "All dates move by the same private offset per patient. Original event ages are retained."
                    : "Shifting is off.",
                ],
                [
                  "Scope",
                  "Pseudonymization reduces direct identification risk. Protect the database and key separately. This local prototype has no multi-user authorization.",
                ],
              ]}
            />
          </section>
          <section className="playground">
            <h2>Privacy playground</h2>
            <p>
              Try an API request. Invalid fields and unsupported increments are
              rejected before query execution.
            </p>
            {[
              ["Primary cohort", {}],
              ["Individual request", { patient: "synthetic" }],
              ["Off-grid threshold", { threshold: 5.71 }],
              ["Unapproved age", { age: 19 }],
            ].map(([name, x]: any) => (
              <button
                className="wide"
                key={name}
                onClick={async () => {
                  try {
                    const v = await api("query", x);
                    show(
                      name +
                        " · " +
                        (v.count == null
                          ? "Withheld"
                          : fmt(v.count) + " patients"),
                    );
                  } catch {
                    show(name + " · Request rejected");
                  }
                }}
              >
                {name}
                <ArrowRight />
              </button>
            ))}
            <article aria-live="polite">{response}</article>
            <footer>
              See the assurance lab for small-group and complement checks.
            </footer>
            <button className="wide" onClick={() => go(4)}>
              Open assurance lab
            </button>
          </section>
        </div>
      )}
      {page === 4 && (
        <>
          <Evidence />
          <div className="audit-label">Isolated safety fixture</div>
          <div className="metrics">
            {[
              ["Canary markers", audit.markers],
              ["Scanned outputs", audit.surfaces],
              ["Identifiers found", audit.leaks],
              [
                "Probes blocked",
                audit.attempts ? audit.blocked + " / " + audit.attempts : null,
              ],
            ].map(([label, n]) => (
              <div key={label}>
                <span>{label}</span>
                <b>{n ?? "—"}</b>
              </div>
            ))}
          </div>
          <div className="split">
            <section>
              <h2>
                Safety tests{" "}
                {audit.checks && (
                  <button className="link" onClick={() => exportFile(audit)}>
                    Export <Download />
                  </button>
                )}
              </h2>
              <Checks rows={audit.checks} />
            </section>
            <div className="grid gap-5 content-start">
              <section>
                <span className="folio">Full dataset</span>
                <h2>Unchanged answers</h2>
                <Checks rows={tests} />
                <small>
                  Full input reruns · python sieve.py invariants --data-dir PATH
                </small>
              </section>
              <section className="canary">
                <h2>Full dataset canary</h2>
                {audit.full ? (
                  <>
                    <p>
                      {audit.full.markers} planted identifiers ·{" "}
                      {audit.full.surfaces} outputs scanned · {audit.full.leaks}{" "}
                      leaks
                    </p>
                    <strong>
                      {audit.full.positiveControl
                        ? "One added patient confirmed"
                        : "Check positive control"}
                    </strong>
                    <small>{when(audit.full.created)}</small>
                  </>
                ) : (
                  <small>python sieve.py canary --data-dir PATH</small>
                )}
                <h2 className="mt-5">How the probes work</h2>
                <p>
                  The runner plants synthetic identifiers and scans stored
                  tables, captured output, errors and API responses. It runs the
                  attack demo in strict mode, checking related queries against a
                  synthetic population, including a group containing one
                  patient.
                </p>
              </section>
            </div>
          </div>
        </>
      )}
      {(page === 5 || page === 6) && (
        <div className={page === 5 ? "split explorer collection" : "timeline"}>
          <section>
            <h2>
              Released queries <small>{receipts.length} entries</small>
            </h2>
            {receipts.length === 0 && <p>No released queries yet.</p>}
            {receipts.map((v, i) => (
              <button
                key={v.id + "-" + i}
                className={
                  "record " + (i === selected && page === 5 ? "active" : "")
                }
                onClick={() => (page === 6 ? go(5, v.id) : choose(i))}
              >
                <div>
                  {v.query.drug || v.query.diagnosis || v.query.lab}{" "}
                  {v.query.lab &&
                    " · " +
                      (v.query.category ||
                        v.query.operator + " " + v.query.threshold)}
                  <small>
                    {when(v.time)} · {v.id}
                  </small>
                </div>
                <span>{fmt(v.count)} patients</span>
                {page === 6 && <ArrowRight />}
              </button>
            ))}
          </section>
          {page === 5 && r && (
            <section className="receipt">
              <h2>Receipt · {r.id}</h2>
              <div className="outcome">
                <b>{fmt(r.count)}</b>
                <div>
                  Distinct patients
                  <small>
                    {r.verified ? "Independently verified" : "Custom SQL query"}
                  </small>
                </div>
              </div>
              {Object.entries(r.query)
                .filter(([k]) => {
                  if (["operator", "threshold"].includes(k))
                    return r.query.lab && !r.query.category;
                  if (k === "category") return !!r.query.category;
                  if (["window", "timing"].includes(k))
                    return r.query.lab && r.query.drug;
                  if (k === "at")
                    return r.query.age > 0 || r.query.maximum < 120;
                  return true;
                })
                .map(([k, v]: any) => (
                  <article className="check" key={k}>
                    <span className="capitalize">{k}</span>
                    <strong className="ml-auto">
                      {v === ""
                        ? "Any"
                        : (k === "maximum" && v === 120) ||
                            (k === "window" && !v)
                          ? "No limit"
                          : v}
                    </strong>
                  </article>
                ))}
              <small className="break-all">
                Pipeline {r.pipeline} · Dataset SHA-256 {r.version}
              </small>
              <button className="wide" onClick={() => exportFile(r)}>
                <Download />
                Download JSON
              </button>
              <button className="wide" onClick={() => window.print()}>
                <Printer />
                Print / Save PDF
              </button>
            </section>
          )}
        </div>
      )}
      {page === 7 && (
        <div className="preferences">
          <section>
            <h2>Workspace preferences</h2>
            <List
              items={[
                ["Storage", "Local DuckDB · " + meta.version.slice(0, 12)],
                ["API", "Loopback only · aggregate queries"],
                ["Pipeline", "Sieve 2.0 · " + when(meta.created)],
              ]}
            />
          </section>
          <section className="density">
            <h2>Table density</h2>
            <p>Adjust the spacing in source tables on this device.</p>
            <div aria-hidden="true" className="density-demo">
              {[31, 42, 25, 34].map((w) => (
                <div key={w}>
                  <span style={{ width: w + "%" }} />
                </div>
              ))}
            </div>
            <label>
              Compact table rows
              <input
                type="checkbox"
                checked={dense}
                onChange={(e) => {
                  compact(e.target.checked);
                  localStorage.dense = e.target.checked;
                  document.body.classList.toggle("dense", e.target.checked);
                }}
              />{" "}
            </label>
          </section>
        </div>
      )}
    </>
  );
}
