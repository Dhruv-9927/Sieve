import { useState } from "react";
import { ArrowRight } from "lucide-react";
// Intentionally bounded grammar. A draft always requires explicit review and execution.
export function Shortcut({ cat, initial, apply }: any) {
  const [text, set] = useState(""),
    [error, fail] = useState("");
  function draft(e: any) {
    e.preventDefault();
    const s = text.trim().toLowerCase().replace(/\?$/, "");
    const study = s.match(
      /^(?:how many )?(?:patients with )?hba1c (above|below|at least|at most) (\d+(?:\.\d+)?)%?(?: within (30|90|180|365) days)?(?: (after|before) metformin)?$/,
    );
    const age = s.match(
      /^(?:age|aged) (\d+)(?: to (\d+))? at (diagnosis|medication|lab)$/,
    );
    const drug = s.match(/^(?:how many )?patients (?:taking|on) (.+)$/);
    let q = { ...initial };
    const ops: any = {
      above: ">",
      below: "<",
      "at least": ">=",
      "at most": "<=",
    };
    if (study && cat.a1c.includes(+study[2])) {
      q = {
        ...q,
        operator: ops[study[1]],
        threshold: +study[2],
        window: Number(study[3] || 0),
        timing: study[4] || "after",
      };
    } else if (
      age &&
      cat.ages.includes(+age[1]) &&
      cat.ages.includes(+(age[2] || 120)) &&
      +age[1] <= +(age[2] || 120)
    ) {
      q = { ...q, age: +age[1], maximum: +(age[2] || 120), at: age[3] };
    } else if (drug && cat.drug.includes(drug[1])) {
      q = {
        ...q,
        drug: drug[1],
        age: 0,
        diagnosis: "",
        lab: "",
        timing: "any",
      };
    } else {
      return fail("Use a supported phrase and an interval from the form.");
    }
    fail("");
    apply(q);
    set("");
  }
  return (
    <details>
      <summary>Draft criteria from a phrase</summary>
      <p>
        Start from the primary cohort, or request a drug alone. Review the draft
        below before running it.
      </p>
      <form onSubmit={draft}>
        <input
          aria-label="Research phrase"
          maxLength={140}
          placeholder="HbA1c above 6% within 90 days after metformin"
          value={text}
          onChange={(e) => set(e.target.value)}
        />
        <button>
          Apply <ArrowRight />
        </button>
      </form>
      <small>
        Try “age 40 to 60 at diagnosis” or “patients taking metformin”.
      </small>
      {error && <p role="alert">{error}</p>}
    </details>
  );
}
