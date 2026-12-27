import { useState, useEffect } from "react";
import { api, exportFile, when } from "./main";
import { Download, Printer } from "lucide-react";
export function Evidence() {
  const [doc, load] = useState<any>();
  useEffect(() => {
    api("certificate").then(load);
  }, []);
  return (
    <section className="certificate">
      {doc?.status === "Passed" && (
        <svg
          className="seal"
          viewBox="-100 -100 200 200"
          fill="none"
          stroke="currentColor"
          aria-hidden="true"
        >
          {Array.from({ length: 30 }, (_, i) => (
            <ellipse
              key={i}
              transform={`rotate(${i * 6})`}
              rx="58"
              ry="91"
              strokeWidth=".65"
            />
          ))}
          <circle r="49" />
          <path d="M-22 0L-6 15L23 -17" strokeWidth="4" />
        </svg>
      )}
      <h2>Dataset acceptance certificate</h2>
      {doc?.version ? (
        <>
          <h3>
            {doc.status} · {doc.checks.filter((v: any) => v.passed).length}{" "}
            checks passed
          </h3>
          <p>
            Evaluated {when(doc.created)} · Archive comparison{" "}
            {doc.archive.toLowerCase()}
          </p>
          <small className="break-all">Dataset SHA-256 {doc.version}</small>

          <div className="flex gap-2 flex-wrap mt-4">
            <button onClick={() => exportFile(doc)}>
              <Download />
              Certificate
            </button>
            <button onClick={() => window.print()}>
              <Printer />
              Print
            </button>
          </div>
        </>
      ) : (
        <p>Run python sieve.py judge --data-dir PATH to evaluate this build.</p>
      )}
    </section>
  );
}
export function Quality({ meta }: any) {
  const m = meta.files.medications,
    o = meta.files.observations;
  return (
    <section className="coverage">
      <h2>Normalization coverage</h2>
      <div className="coverage-grid">
        {[
          [m, "Ingredient mappings", "Prescription ingredients"],
          [o, "Numeric results", "Quantitative observations"],
          [o, "Coded categories", "Approved categories"],
          [o, "Units standardized", "Measurement conversions"],
        ].map(([file, key, label]) => {
          const value = file.profile[key];
          return (
            <div className="step" key={key}>
              <strong>
                {label}
                <span className="ml-auto">
                  {value == null || !file.accepted
                    ? "Withheld"
                    : ((100 * value) / file.accepted).toFixed(2) + "%"}
                </span>
              </strong>
              {value != null && file.accepted > 0 && (
                <div>
                  <div style={{ width: (100 * value) / file.accepted + "%" }} />
                </div>
              )}
            </div>
          );
        })}
      </div>
      <p>
        Percentages use retained rows in each source. A prescription can be
        partially mapped. Review flagged combinations separately.
      </p>
      <details>
        <summary>Illustrative transformations</summary>
        <p>Metformin HCl 500 MG / Aspirin 81 MG → metformin + aspirin</p>
        <p>Test 10834-0 · 35 g/L → 3.5 g/dL</p>
        <p>
          Unindexed filtration rate → restricted quarantine, excluded from
          comparisons
        </p>
      </details>
    </section>
  );
}
