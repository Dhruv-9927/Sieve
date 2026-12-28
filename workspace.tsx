import { useState, useEffect } from "react";
import {
  ShieldCheck,
  LockKeyhole,
  ChevronRight,
  Download,
  ArrowRight,
  RefreshCw,
  Printer,
  Check,
  Play,
  FileText,
  Info,
} from "lucide-react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import {
  api,
  pages,
  fmt,
  when,
  exportFile,
  Title,
  Sources,
  Verified,
} from "./main";

function useData(path: string) {
  const [data, set] = useState<any>(null);
  useEffect(() => {
    api(path)
      .then(set)
      .catch(() => set({ failed: true }));
  }, [path]);
  return data;
}
import { Search, Preview } from "./terms";
function Choice({ name, label, list, x, change }: any) {
  if (["drug", "diagnosis", "lab"].includes(name))
    return <Search {...{ name, label, list, x, change }} />;
  const names: any = {
    "44054006": "Diabetes · 44054006",
    "4548-4": "HbA1c · 4548-4",
    metformin: "Metformin",
    before: "Before initiation",
    after: "After initiation",
    any: "Any day",
    lab: "Lab test",
    medication: "First prescription",
    diagnosis: "Any diagnosis",
    first_diagnosis: "First diagnosis",
  };
  return (
    <label>
      {label}
      <select
        value={x[name]}
        onChange={(e) =>
          change(
            name,
            typeof x[name] === "number"
              ? Number(e.target.value)
              : e.target.value,
          )
        }
      >
        {list.map((v: any) => (
          <option key={v} value={v}>
            {v === ""
              ? "No filter"
              : name === "window"
                ? v
                  ? v + " days"
                  : "No limit"
                : name === "maximum" && v === 120
                  ? "No limit"
                  : names[v] || v}
          </option>
        ))}
      </select>
    </label>
  );
}
function Sensitivity() {
  const rows = useData("sensitivity");
  return (
    <section>
      <h2>
        Threshold sensitivity <small>Primary cohort · HbA1c (%)</small>
      </h2>
      {Array.isArray(rows) && (
        <>
          <ResponsiveContainer width="100%" height={180}>
            <BarChart data={rows}>
              <XAxis dataKey="threshold" axisLine={false} tickLine={false} />
              <YAxis width={30} axisLine={false} tickLine={false} />
              <Tooltip cursor={{ fill: "#f5ece7" }} />
              <Bar
                name="Patients"
                dataKey="count"
                fill="#823b59"
                radius={[4, 4, 0, 0]}
              />
            </BarChart>
          </ResponsiveContainer>
          <p>
            Hidden bars protect small groups and differences between thresholds.
          </p>
        </>
      )}
    </section>
  );
}
// Only plot counts already present in the released study receipt.
function CohortPlot({ r }: any) {
  const n = r.stages.find((s: any) => s.label === "Diagnosis criteria")?.count;
  if (!r.verified || !n || n > 600 || n < r.count) return null;
  const radius = Math.sqrt(n) * 0.54 + 1;
  const points = [];
  for (let y = -Math.ceil(radius * 1.3); y <= Math.ceil(radius * 1.3); y++) {
    for (let x = -Math.ceil(radius); x <= Math.ceil(radius); x++)
      points.push([x + Math.abs(y % 2) * 0.5, (y * Math.sqrt(3)) / 2]);
  }
  const distance = ([x, y]: number[]) => x * x + y * y;
  const rank = ([x, y]: number[]) =>
    (x + radius * 0.55) ** 2 + (y + radius * 0.43) ** 2;
  const cohort = points
    .sort((a, b) => distance(a) - distance(b))
    .slice(0, n)
    .sort((a, b) => rank(a) - rank(b));
  return (
    <figure
      className="cluster"
      aria-label={fmt(r.count) + " of " + fmt(n) + " adults qualified"}
    >
      <svg
        viewBox={[-radius, -radius, radius * 2, radius * 2].join(" ")}
        aria-hidden="true"
      >
        {cohort.map(([x, y], i) => (
          <circle
            key={i}
            cx={x}
            cy={y}
            r=".398"
            fill={i < r.count ? "#802d4e" : "#dfc5bf"}
          />
        ))}
      </svg>
      <figcaption>Of {fmt(n)} adults</figcaption>
    </figure>
  );
}

function Result({ r }: any) {
  if (!r)
    return (
      <section>
        <h2>Ready to calculate</h2>
        <p>Run the selected criteria to see approved counts.</p>
      </section>
    );
  if (r.count == null)
    return (
      <section>
        <h2>
          Result withheld <LockKeyhole />
        </h2>
        <p>
          This request did not meet the release policy. Sieve protects small
          groups and their complements. Strict mode also checks earlier
          releases. Try broader criteria.
        </p>
      </section>
    );
  return (
    <section>
      <h2>
        Cohort breakdown{" "}
        {r.verified ? (
          <Verified />
        ) : (
          <span className="ok">
            <ShieldCheck />
            Policy checked
          </span>
        )}
      </h2>
      <div className="picture">
        <div>
          <b>{fmt(r.count)}</b>
          <p>Distinct patients</p>
          <button onClick={() => exportFile(r)}>
            <Download />
            Receipt
          </button>
        </div>
        <CohortPlot r={r} />
      </div>
      {r.stages.map(({ label, count }: any) => (
        <div className="step" key={label}>
          <strong>
            {label}
            <span className="ml-auto">{fmt(count)}</span>
          </strong>
          {count != null && r.stages[0].count ? (
            <div>
              <div style={{ width: (100 * count) / r.stages[0].count + "%" }} />
            </div>
          ) : (
            <small>Hidden by release policy</small>
          )}
        </div>
      ))}
      <footer>
        {r.verified
          ? "Exact membership confirmed against the original CSVs."
          : "Custom query · SQL calculation only"}
      </footer>
    </section>
  );
}
function anchorKey(at: string) {
  return at === "medication"
    ? "drug"
    : at === "first_diagnosis"
      ? "diagnosis"
      : at;
}
function Explorer({ meta }: any) {
  const initial = meta.primary.query || {
    drug: "metformin",
    diagnosis: "44054006",
    lab: "4548-4",
    age: 18,
    maximum: 120,
    at: "medication",
    operator: ">",
    threshold: 5.7,
    timing: "after",
    window: 0,
  };
  const [x, set] = useState(initial),
    [r, result] = useState(meta.primary),
    [busy, wait] = useState(false),
    [error, fail] = useState(""),
    [chart, show] = useState(false);
  const cat = useData("catalog");
  if (!cat || cat.failed)
    return <p>{cat ? "Catalog unavailable" : "Loading catalog…"}</p>;
  function change(name: string, v: any) {
    const next = { ...x, [name]: v };
    if (name === "lab") next.category = cat.categorical[v]?.[0] || "";
    if (name === "lab") {
      const allowed = cat.thresholds[v] ?? cat.steps;
      const preferred = v === "4548-4" ? 5.7 : 5;
      next.threshold = allowed.includes(preferred) ? preferred : allowed[0];
    }
    if (!next.lab || !next.drug) next.timing = "any";
    if (next.timing === "any") next.window = 0;
    if (!next[anchorKey(next.at)])
      next.at = next.drug ? "medication" : next.diagnosis ? "diagnosis" : "lab";
    set(next);
    result(null);
    fail("");
  }
  const field = (name: string, label: string, list: any[]) => (
    <Choice {...{ x, name, label, list, change }} />
  );
  async function run() {
    wait(true);
    fail("");
    try {
      result(await api("query", x));
      requestAnimationFrame(() => {
        document
          .querySelector(".page1 .explorer > section:nth-child(2)")
          ?.scrollIntoView({ block: "nearest" });
      });
    } catch (e) {
      fail(String(e));
    } finally {
      wait(false);
    }
  }
  return (
    <>
      <Title
        name="Research explorer"
        desc="Select clinical events and compare the patients who meet each criterion."
      >
        <button
          disabled={busy}
          onClick={() => {
            set(initial);
            result(meta.primary);
            fail("");
          }}
        >
          <RefreshCw />
          Restore primary
        </button>
      </Title>
      <div className="split explorer">
        <section>
          <div className="query-actions">
            <h2>Eligibility criteria</h2>{" "}
            <button
              className="primary"
              disabled={(!x.drug && !x.diagnosis && !x.lab) || busy}
              onClick={run}
            >
              {busy ? "Calculating…" : "Run query"}
              <ArrowRight />
            </button>
          </div>
          <fieldset disabled={busy}>
            {field("diagnosis", "Diagnosis · SNOMED", ["", ...cat.diagnosis])}
            {field("drug", "Generic ingredient", ["", ...cat.drug])}
            <div className="fields">
              {field("age", "Minimum age", cat.ages)}
              {field("maximum", "Maximum age", cat.ages)}
              {field(
                "at",
                "Age at",
                ["medication", "diagnosis", "first_diagnosis", "lab"].filter(
                  (a) => x[anchorKey(a)],
                ),
              )}
            </div>
            {field("lab", "Laboratory test · code", [
              "",
              ...new Set([
                ...Object.keys(cat.lab),
                ...Object.keys(cat.categorical),
              ]),
            ])}
            {x.category
              ? field("category", "Category", cat.categorical[x.lab])
              : x.lab && (
                  <div className="fields">
                    {field("operator", "Comparison", [">", ">=", "<", "<="])}
                    {field(
                      "threshold",
                      "Threshold · " + cat.lab[x.lab],
                      cat.thresholds[x.lab] ?? cat.steps,
                    )}
                  </div>
                )}
            {x.lab && x.drug && (
              <div className="fields">
                {field("timing", "Lab timing", ["after", "before", "any"])}
                {x.timing !== "any" && field("window", "Within", cat.windows)}
              </div>
            )}
            <Preview x={x} cat={cat} />
            <small>
              Before and after exclude the prescription date. Diagnosis can
              occur on any date.
            </small>
            {error && <p role="alert">{error}</p>}
          </fieldset>
        </section>
        <Result r={r} />
      </div>
      {chart ? (
        <Sensitivity />
      ) : (
        <button onClick={() => show(true)}>
          Compare primary HbA1c thresholds <ArrowRight />
        </button>
      )}
    </>
  );
}
export function Workspace(props: any) {
  if (props.page === 1) return <Explorer {...props} />;
  return <Panels {...props} />;
}

import { Panels } from "./panels";
