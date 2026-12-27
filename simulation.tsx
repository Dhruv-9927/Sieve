import { useState, useEffect } from "react";
import {
  LineChart,
  Line,
  ResponsiveContainer,
  XAxis,
  YAxis,
  Tooltip,
} from "recharts";
import { Check, X, Radio, RotateCcw } from "lucide-react";
import { Title, api } from "./main";
const base = {
  born: "2002-01-01",
  start: "2020-01-01",
  diagnosis: "2021-01-01",
  tested: "2020-01-02",
  drug: "Metformin 500 MG",
  value: 6.2,
};
function Timeline() {
  const [sample, set] = useState<any>(base),
    [r, load] = useState<any>();
  useEffect(() => {
    let active = true;
    load(null);
    const t = setTimeout(
      () =>
        api("simulation/timeline", {
          ...sample,
          diagnosis: sample.diagnosis || null,
        })
          .then((v) => active && load(v))
          .catch(() => active && load({ error: true })),
      180,
    );
    return () => {
      active = false;
      clearTimeout(t);
    };
  }, [sample]);
  return (
    <>
      <div className="split explorer">
        <section>
          <h2>
            Fictional patient A
            <button className="link" onClick={() => set(base)}>
              <RotateCcw />
              Reset
            </button>
          </h2>
          <p>
            Illustrative events only. Never enter real data. Clear the diagnosis
            date to model a missing diagnosis.
          </p>
          {Object.entries({
            born: "Birth date",
            start: "First prescription",
            drug: "Medication",
            diagnosis: "Diabetes diagnosis",
            tested: "HbA1c collection",
            value: "HbA1c (%)",
          }).map(([key, label]) => (
            <label key={key} className="block my-3 text-sm">
              {label}
              <input
                className="formInput"
                type={
                  key === "value" ? "number" : key === "drug" ? "text" : "date"
                }
                step={key === "value" ? 0.1 : undefined}
                value={sample[key]}
                onChange={(e) => set({ ...sample, [key]: e.target.value })}
              />
            </label>
          ))}
          <button
            className="wide"
            onClick={() => set({ ...sample, tested: sample.start })}
          >
            Try a same-day result
          </button>
        </section>
        <section>
          <h2>Eligibility decision</h2>
          {r?.checks ? (
            <>
              <h3 style={{ color: r.included ? "#007765" : "#94500b" }}>
                {r.included ? "Included" : "Excluded"}
              </h3>
              <p>
                Age at start {r.age} · Lab interval {r.gap} days
              </p>
              <div className="my-5">
                {Object.entries(r.checks).map(([k, v]) => (
                  <article key={k}>
                    {v ? <Check color="teal" /> : <X color="brown" />}
                    {k}
                  </article>
                ))}
              </div>
              <h2>Clinical timeline</h2>
              {[
                ["Born", sample.born],
                ["Diabetes", sample.diagnosis],
                ["Metformin check", sample.start],
                ["Lab", sample.tested],
              ]
                .filter((e) => e[1])
                .sort((a, b) => a[1].localeCompare(b[1]))
                .map(([label, date]) => (
                  <article key={label} className="check">
                    <i className="on" />
                    {label}
                    <small className="ml-auto">{date}</small>
                  </article>
                ))}
            </>
          ) : (
            <p>
              {r?.error
                ? "Check the input dates and values."
                : "Checking eligibility…"}
            </p>
          )}
        </section>
      </div>
    </>
  );
}
function Feed() {
  const [data, load] = useState<any>(),
    [rows, log] = useState<any[]>([]),
    [on, set] = useState(true),
    [status, mark] = useState("Connecting");
  useEffect(() => {
    api("simulation/forecast").then(load);
  }, []);
  useEffect(() => {
    if (!on) return;
    const s = new EventSource("/api/simulation/events");
    s.onopen = () => mark("Live");
    s.onerror = () => mark("Reconnecting");
    s.onmessage = (e) => log((old) => [JSON.parse(e.data), ...old].slice(0, 6));
    return () => s.close();
  }, [on]);
  function inject() {
    return api("simulation/hospital", {
      simulation: "SIEVE-SYNTHETIC",
      observation: {
        resourceType: "Observation",
        status: "final",
        code: { coding: [{ system: "http://loinc.org", code: "4548-4" }] },
        valueQuantity: { unit: "%", value: 6.2 },
      },
    });
  }
  return (
    <div className="split">
      <section>
        <h2>Next-hour lab workload</h2>
        <p>
          Rolling nine-neighbor model trained on 14 days of simulated hourly
          volume. The replay advances one hour every two seconds.
        </p>
        {data && (
          <>
            <div className="preview">
              <strong>{data.mae} tests mean absolute error</strong>
              <small>
                Prior-hour baseline {data.baseline} · {data.hours} evaluation
                hours
              </small>
            </div>
            <ResponsiveContainer width="100%" height={270}>
              <LineChart data={data.series}>
                <XAxis dataKey="hour" />
                <YAxis width={30} />
                <Tooltip />
                <Line dataKey="actual" stroke="#77889b" dot={false} />
                <Line
                  dataKey="predicted"
                  stroke="#007562"
                  strokeWidth={2}
                  dot={false}
                />
              </LineChart>
            </ResponsiveContainer>
            <p>
              Green shows predictions. Gray shows synthetic test volume. This
              model has no clinical use.
            </p>
          </>
        )}
      </section>
      <section>
        <h2>
          <Radio />
          {on ? status : "Paused"}{" "}
          <button onClick={() => set(!on)}>{on ? "Pause" : "Resume"}</button>
        </h2>
        <p>
          Isolated event stream for synthetic hospital integrations. Events
          never enter the research database.
        </p>
        <button
          className="wide"
          disabled={!on || status !== "Live"}
          onClick={inject}
        >
          Send mock FHIR observation
        </button>
        {rows.map((v, i) => (
          <article key={i} className="check">
            <div>
              <strong>{v.source}</strong>
              <small>
                {v.value != null
                  ? "HbA1c · " + v.value + "%"
                  : v.hour +
                    ":00 · " +
                    v.load +
                    " tests · Next hour " +
                    v.prediction}
              </small>
            </div>
          </article>
        ))}
      </section>
    </div>
  );
}
export function Simulation() {
  const [tab, change] = useState(false);
  return (
    <>
      <Title
        name="Simulation lab"
        desc="Fictional records only · Independent of research data"
      />
      <div className="flex flex-wrap gap-2">
        <button className={!tab ? "active" : ""} onClick={() => change(false)}>
          Patient timeline
        </button>
        <button className={tab ? "active" : ""} onClick={() => change(true)}>
          Hospital feed & predictions
        </button>
      </div>
      {tab ? <Feed /> : <Timeline />}
    </>
  );
}
