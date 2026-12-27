import { useState, useEffect } from "react";
import { api, exportFile, when } from "./main";
import { Download, Printer, ShieldCheck } from "lucide-react";
export function Evidence() {
  const [doc, load] = useState<any>(),
    [chain, set] = useState<any>();
  useEffect(() => {
    api("chain").then(set);
    api("certificate").then(load);
  }, []);
  return (
    <div className="split">
      <section>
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
            <small className="break-all">Audit block {doc.block}</small>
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
          <p>
            Run python sieve.py judge --data-dir PATH to evaluate this build.
          </p>
        )}
      </section>
      <section>
        <h2>
          Private audit chain <ShieldCheck />
        </h2>
        {chain?.valid ? (
          <>
            <strong>{chain.height} signed blocks · Verified</strong>
            <p>
              Single local writer. Save the head independently to detect
              replacement or truncation.
            </p>
            <details>
              <summary>Inspect recent blocks</summary>
              {chain.blocks.map((b: any) => (
                <article className="check" key={b.height}>
                  <div className="min-w-0">
                    <strong>
                      #{b.height} {b.kind}
                    </strong>
                    <small>{when(b.created)}</small>
                    <small className="break-all">{b.digest}</small>
                  </div>
                </article>
              ))}
            </details>
            <button onClick={() => exportFile(chain)}>Export checkpoint</button>
          </>
        ) : (
          <p>{chain ? "Verification failed" : "Verifying…"}</p>
        )}
      </section>
    </div>
  );
}
export function Quality({ meta }: any) {
  const m = meta.files.medications,
    o = meta.files.observations;
  return (
    <section>
      <h2>Normalization coverage</h2>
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
