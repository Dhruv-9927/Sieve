import { useState as state, useEffect } from "react";
import { createRoot } from "react-dom/client";
import "@fontsource-variable/inter";
import {
  PanelLeft,
  LayoutDashboard,
  SlidersHorizontal,
  Database,
  ShieldCheck,
  FileText,
  ArrowUpRight,
  Check,
  ChevronRight,
  ArrowRight,
  LockKeyhole,
  FlaskConical,
  Download,
  Play,
  UsersRound,
  Pill,
  HeartPulse,
  TestTubes,
  Activity,
  Settings2,
  Printer,
  ChartNoAxesCombined,
  Layers3,
  RefreshCw,
  CircleCheck,
  Menu,
} from "lucide-react";
import "./style.css";
import { Workspace } from "./workspace";
export const pages = [
  "Overview",
  "Research explorer",
  "Data quality",
  "Privacy center",
  "Assurance lab",
  "Research receipts",
  "Activity",
  "Settings",
];
const icons = [
  LayoutDashboard,
  SlidersHorizontal,
  Database,
  ShieldCheck,
  FlaskConical,
  FileText,
  Activity,
  Settings2,
];
export const fmt = (n: any) =>
  n == null ? "Withheld" : n.toLocaleString("en-US");
export const when = (s: string) =>
  new Date(s).toLocaleString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
export async function api(path: string, data?: any) {
  const r = await fetch(
    "/api/" + path,
    data
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(data),
        }
      : {},
  );
  if (!r.ok)
    throw Error(
      "Request unavailable. Check the selected filters and try again.",
    );
  return r.json();
}
export function exportFile(r: any) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([JSON.stringify(r, null, 2)], { type: "application/json" }),
  );
  a.download = "sieve-" + (r.id || "summary") + ".json";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 500);
}
export function Title({ name, desc, children }: any) {
  return (
    <header>
      <div>
        <h1>{name}</h1>
        <p>{desc}</p>
      </div>
      {children}
    </header>
  );
}
export function Verified({ yes = true }: any) {
  return (
    <span className={yes ? "ok" : "muted"}>
      {yes ? <CircleCheck /> : <LockKeyhole />}
      {yes ? "Verified" : "Withheld"}
    </span>
  );
}
export function Sources({ meta, go, full = false }: any) {
  return (
    <section>
      <h2>
        Data sources{" "}
        {go && (
          <button className="link" onClick={() => go(2)}>
            View quality <ArrowRight />
          </button>
        )}
      </h2>
      <div className="overflow-auto">
        <table>
          <thead>
            <tr>
              {[
                "Source file",
                "Input rows",
                "Accepted",
                "Duplicates",
                "Rejected",
                "Accounting",
              ].map((k) => (
                <th key={k}>{k}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {Object.entries(meta.files).map(([name, f]: any, i) => {
              let Icon = [UsersRound, HeartPulse, Pill, TestTubes][i];
              return (
                <tr key={name}>
                  <td>
                    <strong>
                      <Icon />
                      {name}.csv
                    </strong>
                  </td>
                  {["total", "accepted", "duplicates", "rejected"].map((k) => (
                    <td key={k}>{fmt(f[k])}</td>
                  ))}
                  <td>
                    <Verified
                      yes={
                        f.total != null &&
                        f.total === f.accepted + f.duplicates + f.rejected
                      }
                    />
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
}
function Overview({ meta, go }: any) {
  const r = meta.primary,
    base = r.stages?.find((s: any) => s.label === "Diagnosis criteria")?.count;
  const total = Object.values(meta.files).reduce(
    (a: number, f: any) => (a == null || f.total == null ? null : a + f.total),
    0,
  );
  return (
    <>
      <Title
        name="Overview"
        desc={"Clinical research workspace · Updated " + when(meta.created)}
      >
        <button onClick={() => exportFile(meta)}>
          <Download />
          Export summary
        </button>
      </Title>
      <div className="metrics">
        {["Patients", "Conditions", "Medications", "Observations"].map(
          (label, i) => {
            const Icon = [UsersRound, HeartPulse, Pill, TestTubes][i];
            return (
              <div key={label}>
                <span>
                  <Icon />
                  {label}
                </span>
                <b>{fmt(meta.files[label.toLowerCase()].total)}</b>
              </div>
            );
          },
        )}
      </div>
      <div className="split">
        <section className="featured">
          <h2>
            <span className="eyebrow">Primary cohort</span>
            <button className="link" onClick={() => go(1)}>
              Explore <ArrowUpRight />
            </button>
          </h2>
          <h3>Metformin and elevated HbA1c</h3>
          <p>
            Adults with type 2 diabetes and HbA1c above 5.7% on a later day than
            their first metformin prescription.
          </p>
          <div className="picture">
            <div>
              <b>{fmt(r.count)}</b>
              <p>Eligible patients</p>
            </div>
            {base && r.count != null && base <= 600 && (
              <div
                className="dots"
                style={{
                  gridTemplateColumns:
                    "repeat(" + Math.ceil(base / 8) + ",1fr)",
                }}
                aria-label={r.count + " of " + base}
              >
                {Array.from({ length: base }, (_, i) => (
                  <i key={i} className={i < r.count ? "on" : ""} />
                ))}
              </div>
            )}
          </div>
          {base && r.count != null && (
            <footer>
              <i className="on" />
              {((100 * r.count) / base).toFixed(1)}% of {fmt(base)} adults
              meeting the drug and diagnosis criteria
            </footer>
          )}
        </section>
        <section>
          <h2>
            Verification <ShieldCheck />
          </h2>
          {[
            [
              "Independent calculation",
              r.verified ? "Raw CSV and SQL agree" : "Check unavailable",
            ],
            ["Row accounting", fmt(total) + " input rows"],
            [
              "Date protection",
              meta.shifted ? "Event ages preserved" : "Shifting disabled",
            ],
            [
              meta.strict ? "Strict privacy" : "Standard privacy",
              "Minimum " +
                meta.minimum +
                " · History checks " +
                (meta.strict ? "on" : "off"),
            ],
          ].map(([t, s], i) => (
            <article key={t}>
              <em>{i === 0 && !r.verified ? <LockKeyhole /> : <Check />}</em>
              <div>
                <strong>{t}</strong>
                <small>{s}</small>
              </div>
            </article>
          ))}
          <button className="wide" onClick={() => go(4)}>
            Open assurance lab <ChevronRight />
          </button>
        </section>
      </div>
      <Sources meta={meta} go={go} />
    </>
  );
}
function App() {
  const [page, set] = state(
      Math.max(0, pages.indexOf(decodeURIComponent(location.hash.slice(1)))),
    ),
    [mini, toggle] = state(false),
    [meta, load] = state<any>(),
    [error, fail] = state(false);
  useEffect(() => {
    api("overview")
      .then(load)
      .catch(() => fail(true));
    window.onhashchange = () =>
      set(
        Math.max(0, pages.indexOf(decodeURIComponent(location.hash.slice(1)))),
      );
  }, []);
  function go(i: number) {
    location.hash = pages[i];
    set(i);
    window.scrollTo(0, 0);
    if (innerWidth < 800) toggle(false);
  }
  return (
    <div className={mini ? "shell mini" : "shell"}>
      <aside>
        <div className="brand">
          <svg viewBox="0 0 32 32" width="32" height="32">
            <path
              d="M1 3H31L25 10H1ZM1 13H23L17 20H1ZM1 23H15L9 30H1Z"
              fill="#008372"
            />
          </svg>
          Sieve
        </div>
        {pages.map((p, i) => {
          const I = icons[i];
          return (
            <div key={p}>
              {[0, 3, 5].includes(i) && (
                <label>
                  {i === 0 ? "Workspace" : i === 3 ? "Governance" : "Library"}
                </label>
              )}
              <button
                title={p}
                className={page === i ? "active" : ""}
                onClick={() => go(i)}
              >
                <I />
                {p}
              </button>
            </div>
          );
        })}
        <div className="bottom">
          <LockKeyhole />
          <div>
            Local workspace<small>Aggregate access</small>
          </div>
        </div>
      </aside>
      <main>
        <nav>
          <button aria-label="Toggle navigation" onClick={() => toggle(!mini)}>
            <PanelLeft />
          </button>
          <span>Workspace</span>
          <ChevronRight />
          {pages[page]}
          {meta ? (
            <button
              className="mode-link"
              onClick={() => go(3)}
              title={
                "Open privacy center · Cross-query history checks " +
                (meta.strict ? "on" : "off")
              }
            >
              <ShieldCheck />
              {meta.strict ? "Strict" : "Standard"} privacy
            </button>
          ) : (
            <div className="ml-auto">
              {error ? "Disconnected" : "Connecting"}
            </div>
          )}
        </nav>
        <div className="content">
          {!meta ? (
            <p>
              {error
                ? "Could not connect to Sieve. Restart the local service."
                : "Loading research workspace…"}
            </p>
          ) : page === 0 ? (
            <Overview meta={meta} go={go} />
          ) : (
            <Workspace key={page} {...{ page, meta, go }} />
          )}
        </div>
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
document.body.classList.toggle("dense", localStorage.dense === "true");
