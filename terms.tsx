import { useState } from "react";
const labels: Record<string, string> = {
  "44054006": "Diabetes",
  "4548-4": "HbA1c",
  "63513-6": "Health coverage",
  "72166-2": "Smoking status",
  "29463-7": "Body weight",
  "8302-2": "Body height",
  "39156-5": "Body mass index",
  "13457-7": "LDL cholesterol (calculated)",
  "18262-6": "LDL cholesterol (direct)",
  "718-7": "Hemoglobin",
  "8480-6": "Systolic pressure",
  "8462-4": "Diastolic pressure",
  "2085-9": "HDL cholesterol",
  "59621000": "Hypertension",
  "195967001": "Asthma",
  "13645005": "Chronic obstructive pulmonary disease",
};
function term(v: string) {
  return labels[v] ? labels[v] + " · " + v : v;
}
export function Search({ name, label, list, x, change }: any) {
  const [q, set] = useState(""),
    [open, show] = useState(false);
  const filtered = list.filter(
    (v: string) => !v || term(v).toLowerCase().includes(q.toLowerCase()),
  );
  function select(v: string) {
    change(name, v);
    show(false);
    set("");
  }
  return (
    <div
      className="lookup"
      onBlur={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget)) {
          show(false);
          set("");
        }
      }}
    >
      <label>
        {label}
        <input
          type="search"
          aria-expanded={open}
          placeholder="Search by name or code"
          value={open ? q : term(x[name]) || "No filter"}
          onFocus={() => show(true)}
          onChange={(e) => set(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Escape") e.currentTarget.blur();
            if (e.key === "Enter" && filtered[1]) {
              select(filtered[1]);
              e.currentTarget.blur();
            }
          }}
        />
      </label>
      {open && (
        <div>
          {filtered.map((v: string) => (
            <button key={v} type="button" onClick={() => select(v)}>
              {term(v) || "No filter"}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
export function Preview({ x, cat }: any) {
  const rules = [];
  if (x.diagnosis)
    rules.push("diagnosis of " + term(x.diagnosis) + " on any valid date");
  if (x.drug) rules.push("a prescription for " + x.drug);
  if (x.age || x.maximum !== 120)
    rules.push(
      "age " +
        x.age +
        (x.maximum === 120 ? " or older" : " to " + x.maximum) +
        " at " +
        (x.at === "medication" ? "first prescription" : x.at === "first_diagnosis" ? "first recorded diagnosis" : x.at === "diagnosis" ? "any matching diagnosis" : x.at),
    );
  if (x.lab)
    rules.push(
      term(x.lab) +
        " " +
        (x.category ||
          x.operator + " " + x.threshold + " " + (cat.lab[x.lab] || "")) +
        (x.timing === "any"
          ? " on any date"
          : (x.window ? " within " + x.window + " days" : "") +
            " strictly " +
            x.timing +
            " first prescription"),
    );
  return (
    <div className="preview">
      <strong>Count distinct patients</strong>
      <p>{rules.join(" AND ") || "Select at least one criterion."}</p>
    </div>
  );
}
