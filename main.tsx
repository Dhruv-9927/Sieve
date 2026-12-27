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
import "@fontsource-variable/newsreader";
import "@fontsource-variable/newsreader/wght-italic.css";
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
        <span className="folio">Sieve　 /　 0{pages.indexOf(name) + 1}</span>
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
function Brand() {
  return (
    <div className="brand">
      <svg
        viewBox="0 0 48 48"
        width="42"
        height="42"
        aria-hidden="true"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.35"
      >
        {Array.from({ length: 9 }, (_, i) => (
          <ellipse
            key={i}
            cx="24"
            cy="24"
            rx="10"
            ry="21"
            transform={`rotate(${20 * i} 24 24)`}
          />
        ))}
      </svg>
      Sieve
    </div>
  );
}

function Dial({ count, base }: { count: number | null; base?: number }) {
  const available = !!base && count != null;
  const ticks = available ? Math.min(base, 300) : 180;
  const fill = available ? Math.round((count / base) * ticks) : 0;
  return (
    <div className="dial">
      <svg aria-hidden="true" viewBox="-260 -260 520 520">
        <circle r="156" stroke="#955e71" fill="none" />
        {Array.from({ length: ticks }, (_, i) => (
          <path
            key={i}
            d="M0 -170V-226"
            strokeWidth={Math.min(4, 550 / ticks)}
            stroke={i < fill ? "#ffc4a5" : "#976072"}
            transform={`rotate(${(360 * i) / ticks})`}
          />
        ))}
        {Array.from({ length: 60 }, (_, i) => (
          <path
            key={i}
            d={i % 5 ? "M0 -236V-241" : "M0 -236V-248"}
            stroke="#c38f98"
            transform={`rotate(${6 * i})`}
          />
        ))}
        <circle cy="-245" r="4" fill="#ffc4a5" />
      </svg>
      <div>
        <b
          className={
            count == null
              ? "hidden-count"
              : String(count).length > 3
                ? "long-count"
                : ""
          }
        >
          {fmt(count)}
        </b>
        <span>Eligible patients</span>
      </div>
    </div>
  );
}
function Overview({ meta, go }: any) {
  const r = meta.primary,
    base = r.stages?.find((s: any) => s.label === "Diagnosis criteria")?.count;
  const totals = Object.values(meta.files).map((f: any) => f.total);
  const total = totals.includes(null)
    ? null
    : totals.reduce((a, b) => a + b, 0);
  return (
    <>
      <h1 className="sr-only">Overview</h1>
      <section className="cover">
        <div>
          <div className="rubric">Cohort study　/　01</div>
          <h2>
            Metformin and
            <br />
            <em>elevated HbA1c</em>
          </h2>
          <p>
            Adults with type 2 diabetes whose HbA1c exceeded 5.7% on a later day
            than their first metformin prescription.
          </p>
          <div className="actions">
            <button onClick={() => go(1)}>
              Explore cohort <ArrowRight />
            </button>
            <button onClick={() => go(4)}>
              View verification <ArrowUpRight />
            </button>
          </div>
        </div>
        <Dial count={r.count} base={base} />
      </section>
      <div className="study-strip">
        <div>
          Source population<b>{fmt(meta.files.patients.accepted)}</b>
        </div>
        <div>
          Adult cohort<b>{fmt(base)}</b>
        </div>
        <div>
          Eligibility rate
          <b>
            {base && r.count != null
              ? ((100 * r.count) / base).toFixed(1) + "%"
              : "Withheld"}
          </b>
        </div>
        <div>
          Membership check
          <b>
            {r.verified ? (
              <>
                Verified <ShieldCheck />
              </>
            ) : (
              "Unavailable"
            )}
          </b>
        </div>
      </div>
      <div className="byline">
        <p>
          Adult cohort · Age 18 or older at the first prescription, with
          diabetes recorded on any date.
        </p>
        <button className="link" onClick={() => exportFile(meta)}>
          Export summary <Download />
        </button>
      </div>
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
      <Sources meta={meta} go={go} />
      <section>
        <h2>
          Verification
          <button className="link" onClick={() => go(4)}>
            Open assurance lab <ChevronRight />
          </button>
        </h2>
        <div className="proof">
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
          ].map(([title, s]) => (
            <div key={title}>
              <strong>{title}</strong>
              <small>{s}</small>
            </div>
          ))}
        </div>
      </section>
      <footer>
        Local workspace · Aggregate access{" "}
        <span className="ml-auto">Updated {when(meta.created)}</span>
      </footer>
    </>
  );
}

function App() {
  const [page, set] = state(
      Math.max(0, pages.indexOf(decodeURIComponent(location.hash.slice(1)))),
    ),
    [mini, toggle] = state(false),
    [receiptId, selectReceipt] = state(""),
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
  function go(i: number, id = "") {
    selectReceipt(id);
    location.hash = pages[i];
    set(i);
    window.scrollTo(0, 0);
    if (innerWidth <= 800 || i === 0) toggle(false);
  }
  return (
    <div className={"shell page" + page + (mini ? " mini" : "")}>
      <aside>
        <Brand />
        {pages.map((p, i) => {
          const I = icons[i];
          return (
            <div key={p} className={i > 5 ? "utility" : ""}>
              {[0, 3, 5].includes(i) && (
                <label>
                  {i === 0 ? "Workspace" : i === 3 ? "Governance" : "Library"}
                </label>
              )}
              <button
                title={p}
                aria-current={page === i ? "page" : undefined}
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
          <Brand />
          <span>Workspace</span>
          <ChevronRight />
          <div className="crumb">{pages[page]}</div>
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
            <Workspace key={page} {...{ page, meta, go, receiptId }} />
          )}
        </div>
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
document.body.classList.toggle("dense", localStorage.dense === "true");
