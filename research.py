from pydantic import BaseModel, ConfigDict, model_validator
from typing import Literal
from policy import MINIMUM, visible
import json, os, hashlib
from datetime import datetime, timezone


class Query(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    drug: str = "metformin"
    diagnosis: str = "44054006"
    lab: str = "4548-4"
    category: str = ""
    threshold: float = 5.7
    operator: Literal[">", ">=", "<", "<="] = ">"
    age: int = 18
    maximum: int = 120
    at: Literal["medication", "diagnosis", "first_diagnosis", "lab"] = "medication"
    timing: Literal["after", "before", "any"] = "after"
    window: Literal[0, 30, 90, 180, 365] = 0

    @model_validator(mode="after")
    def validate_query(self):
        if self.age not in AGES or self.maximum not in AGES or self.maximum < self.age:
            raise ValueError("age")
        if not any([self.drug, self.diagnosis, self.lab]):
            raise ValueError("empty")
        if (self.age or self.maximum != 120) and not {
            "medication": self.drug,
            "diagnosis": self.diagnosis,
            "first_diagnosis": self.diagnosis,
            "lab": self.lab,
        }[self.at]:
            raise ValueError("anchor")
        if self.window and self.timing == "any":
            raise ValueError("window requires timing")
        if self.category and not self.lab:
            raise ValueError("missing lab")
        if self.lab and not self.category and self.threshold not in steps(self.lab):
            raise ValueError("threshold")
        if self.timing != "any" and self.lab and not self.drug:
            raise ValueError("timing")
        return self


AGES = [0, 18, *range(20, 121, 5)]


def steps(lab):
    return (
        [4, 4.5, 5, 5.5, 5.7, 6, 6.5, 7, 7.5, 8, 8.5, 9, 9.5, 10, 11, 12, 13, 14]
        if lab == "4548-4"
        else [
            0,
            1,
            2,
            3,
            4,
            5,
            10,
            15,
            20,
            25,
            30,
            40,
            50,
            60,
            70,
            80,
            90,
            100,
            110,
            120,
            130,
            140,
            150,
            160,
            180,
            200,
            250,
            300,
            400,
            500,
            1000,
        ]
    )


def catalog(c):
    import re
    from vocabulary import INGREDIENTS

    total = c.execute("select count(*) from patients").fetchone()[0]

    def approved(sql):
        return [
            row[:-1] for row in c.execute(sql).fetchall() if visible(row[-1], total)
        ]

    drugs = approved(
        "select term,count(distinct p) from (select p,unnest(drug) term from medications) group by term"
    )
    diagnoses = approved("select code,count(distinct p) from conditions group by code")
    labs = approved(
        "select code,unit,count(distinct p) from observations where result is not null group by code,unit order by code"
    )
    allowed_units = set(
        "% kg cm mm kg/m2 g/dL mg/dL mmol/L U/L Cel /min mm[Hg] mL/min/{1.73_m2} {score} {count} {#} {T-score} {nominal} units a pg/mL ng/dl ug/L fL pg ng/mL kU/L m[IU]/L mg/g 10*3/uL 10*6/uL ug/dL K/uL pH".split()
    )
    categorical = {}
    for code, value in approved(
        "select code,category,count(distinct p) from observations where category is not null group by code,category order by code,category"
    ):
        if re.fullmatch(r"[0-9]{1,10}(-[0-9])?", code):
            categorical.setdefault(code, []).append(value)
    return dict(
        drug=sorted(d for (d,) in drugs if d in INGREDIENTS),
        diagnosis=sorted(d for (d,) in diagnoses if re.fullmatch("[0-9]{1,12}", d)),
        lab={
            k: v
            for k, v in labs
            if v in allowed_units and re.fullmatch(r"[0-9]{1,10}(-[0-9])?", k)
        },
        categorical=categorical,
        ages=AGES,
        steps=steps(""),
        a1c=steps("4548-4"),
    )


def cohorts(c, x):
    def select(sql, *args):
        return {r[0] for r in c.execute(sql, args).fetchall()}

    stages = [("All patients", select("select p from patients"))]

    def add(label, group):
        stages.append((label, stages[-1][1] & group))

    age = x.age != 0 or x.maximum != 120

    def limit(anchor):
        if not age or x.at != anchor:
            return "true"
        return f"age_at>={x.age}" + (
            f" and age_at<={x.maximum}" if x.maximum < 120 else ""
        )

    c.execute(
        "create or replace temp table starts as select p,min(day_at) first_day,arg_min(age_at,day_at) age_at from medications where list_contains(drug,?) group by p",
        [x.drug],
    )
    if x.drug:
        add("First prescription", select("select p from starts"))
        if age and x.at == "medication":
            add(
                "Age at initiation",
                select("select p from starts where " + limit("medication")),
            )
    if x.diagnosis and x.at == "first_diagnosis":
        # Rank the matching code before applying age bounds.
        add("First recorded diagnosis", select(
            "select p from (select p,arg_min(age_at,day_at) age_at "
            "from conditions where code=? group by p) where " + limit("first_diagnosis"),
            x.diagnosis,
        ))
    elif x.diagnosis:
        add(
            "Diagnosis criteria",
            select(
                "select distinct p from conditions where code=? and "
                + limit("diagnosis"),
                x.diagnosis,
            ),
        )
    if x.lab:
        sql = "select distinct p from observations o "
        timing = "true"
        if x.timing != "any":
            sql += "join (select p,first_day from starts) using(p) "
            delta = "day_at-first_day" if x.timing == "after" else "first_day-day_at"
            timing = delta + ">0" + (f" and {delta}<={x.window}" if x.window else "")
        if x.category:
            sql += "where code=? and category=? and " + limit("lab") + " and " + timing
            add("Categorical result", select(sql, x.lab, x.category))
            return stages
        sql += (
            "where code=? and result is not null and " + limit("lab") + " and " + timing
        )
        add("Eligible lab test", select(sql, x.lab))
        add(
            "Result threshold",
            select(sql + " and result " + x.operator + " ?", x.lab, x.threshold),
        )
    return stages


class Guard:
    """Split the population by every released query. No nonempty cell may fall below k."""

    def __init__(self, universe, home=None, version="", *, strict=False):
        self.strict = strict
        self.version = version
        population = hashlib.sha256(json.dumps(sorted(universe)).encode()).hexdigest()
        prefix = "population-" if strict else "standard-"
        self.path = home / (prefix + population + ".json") if home else None
        self.archive = []
        self.universe = universe
        self.cells = [universe]
        self.receipts = []
        if self.path:
            legacy = home / ("history-" + version + ".json")
            source = self.path if self.path.exists() or not strict else legacy
            if not source.exists():
                return
            saved = json.loads(source.read_text())
            self.cells = list(map(set, saved["cells"]))
            if set().union(*self.cells) != universe:
                raise ValueError("inconsistent history")
            self.receipts = [
                r
                for r in saved["receipts"]
                if r["version"] == version
                and r.get("pipeline") == "2.0"
                and r.get("minimum") == MINIMUM
            ]
            self.archive = [r for r in saved["receipts"] if r not in self.receipts]

    def release(self, group, parent=None):
        if (
            len(group) < MINIMUM
            or not group <= self.universe
            or (parent is not None and 0 < len(parent - group) < MINIMUM)
        ):
            return None
        if 0 < len(self.universe - group) < MINIMUM:
            return None
        if not self.strict:
            return len(group)
        candidate = []
        for cell in self.cells:
            for block in (cell & group, cell - group):
                if 0 < len(block) < MINIMUM:
                    return None
                if block:
                    candidate.append(block)
        self.cells = candidate
        return len(group)

    def save(self):
        if self.path:
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(
                json.dumps(
                    dict(
                        cells=[sorted(x) for x in self.cells],
                        receipts=self.archive + self.receipts,
                    )
                )
            )
            os.replace(tmp, self.path)


def run(c, x, guard, meta, record=True):
    stages = cohorts(c, x)
    # Evaluate the answer before ancillary chart data.
    values = [None] * len(stages)
    for i in reversed(range(len(stages))):
        if i < len(stages) - 1 and values[-1] is None:
            break
        values[i] = guard.release(stages[i][1], stages[i - 1][1] if i else None)
    if values[-1] is None:
        guard.save()
        return dict(status="suppressed", count=None)
    receipt = dict(
        status="released",
        count=values[-1],
        stages=[dict(label=s[0], count=v) for s, v in zip(stages, values)],
        query=x.model_dump(),
        version=meta["version"],
        pipeline="2.0",
        minimum=MINIMUM,
        strict=guard.strict,
        verified=x == Query() and meta["verified"],
        time=datetime.now(timezone.utc).isoformat(),
    )
    receipt["id"] = hashlib.sha256(json.dumps(receipt).encode()).hexdigest()[:12]
    if record:
        guard.receipts.insert(0, receipt)
    guard.save()
    return receipt
