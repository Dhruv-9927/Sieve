import duckdb, hmac, hashlib, json, secrets, os, tempfile
from pathlib import Path
from datetime import datetime, timezone
from normalize import classify, unit
from raw import FILES, reference
from source_csv import prepared, InputFailure


def audit_version(root, home):
    """Require the audit input to match the published database."""
    digest = hashlib.sha256()
    for name in FILES:
        with (root / (name + ".csv")).open("rb") as f:
            digest.update(hashlib.file_digest(f, "sha256").digest())
    with duckdb.connect(str(home / "clinical.duckdb"), read_only=True) as c:
        version = json.loads(c.execute("select document from metadata").fetchone()[0])[
            "version"
        ]
    if version != digest.hexdigest():
        raise ValueError("Audit input differs from published version")
    return version


def token_fn(key):
    return lambda p: hmac.digest(key, p.encode(), "sha256").hex()


def ingest(root, c, key, shift=True):
    q = c.execute
    q("set enable_progress_bar=false")
    token = token_fn(key)
    q("create temp table audit(src varchar, ordinal bigint, reason varchar)")
    stats = {}
    fingerprint = hashlib.sha256()
    q("""create macro calendar(x) as case when try_cast(x as timestamp) is not null then try_cast(left(x,10) as date) end;
 create macro years(b,d) as year(d)-year(b)-cast(strftime(d,'%m%d')<strftime(b,'%m%d') as int)""")
    for name, required in FILES.items():
        file = root / (name + ".csv")
        with prepared(file, name) as (valid, numbered, malformed, blanks):
            with file.open("rb") as f:
                fingerprint.update(hashlib.file_digest(f, "sha256").digest())
            projection = (
                "cast(seq as bigint) as seq,* exclude(seq)"
                if numbered
                else "row_number() over() as seq,*"
            )
            try:
                q(
                    f"""create or replace temp table src as select {projection} from read_csv(?,header=true,all_varchar=true,parallel=false,delim=',',quote='"',escape='"',max_line_size=16777216)""",
                    [str(valid)],
                )
            except duckdb.Error:
                raise InputFailure(name, "CSV parsing failed") from None
            if malformed:
                c.executemany("insert into audit values (?,?,?)", malformed)
        columns = {x[0].lower() for x in q("describe src").fetchall()}
        if not set(required.split()) <= columns:
            raise ValueError(name + " schema")
        for col in {"deathdate", "stop", "type"} - columns:
            q("alter table src add column " + col + " varchar")
        # Fingerprint all input fields, including encounter and optional metadata.
        q("""create or replace temp table ranked as select *,row_number() over(partition by digest order by seq) as repeat_no from
   (select *,sha256(to_json(t)) digest from (select * exclude(seq) from src) t positional join (select seq from src) s)""")
        if name == "patients":
            if q(
                "select count(*) from (select id from src where id is not null group by id having count(distinct calendar(birthdate))>1)"
            ).fetchone()[0]:
                raise InputFailure(name, "conflicting birth dates")
            q("create temp table keys(id varchar,p varchar,delta int)")
            data = [
                (
                    i,
                    token(i),
                    int(token("offset:" + i)[:8], 16) % 365 + 1 if shift else 0,
                )
                for (i,) in q(
                    "select distinct id from src where id is not null"
                ).fetchall()
            ]
            if data:
                c.executemany("insert into keys values(?,?,?)", data)
            q("""create temp table assessed as select *,case when id is null then 'missing patient'
    when calendar(birthdate) is null then 'invalid date'
    -- Invalid dates cannot displace a usable record. Prefer a usable
    -- optional death date before the deterministic fingerprint tie-break.
    when row_number() over(partition by id order by
        calendar(birthdate) is null,
        coalesce(calendar(deathdate)>=calendar(birthdate),false) desc,
        digest,seq)>1 then 'duplicate' end as issue from ranked""")
            q("""create temp table people as select id,p,delta,calendar(birthdate) b,calendar(deathdate) death from assessed join keys using(id) where issue is null;
   create table patients as select p,b+delta birth,death+delta death from people""")
        else:
            lab = name == "observations"
            med = name == "medications"
            extra = join = check = ""
            if med:
                q(
                    "create temp table drugs(description varchar,drug varchar[],confidence varchar)"
                )
                pairs = [
                    (s, *classify(s))
                    for (s,) in q(
                        "select distinct description from src where description is not null"
                    ).fetchall()
                ]
                if pairs:
                    c.executemany("insert into drugs values (?,?,?)", pairs)
                join = "left join drugs using(description)"
                extra = ",drug,confidence"
                check = "when coalesce(len(drug),0)=0 then 'unmapped drug'"
            if lab:
                q(
                    "create temp table conversions(code varchar,units varchar,u varchar,factor double)"
                )
                pairs = [
                    (k, v, *unit(k, v))
                    for k, v in q("select distinct code,units from src").fetchall()
                ]
                if pairs:
                    c.executemany("insert into conversions values(?,?,?,?)", pairs)
                join = "left join conversions using(code,units)"
                check = """when value is null then 'missing result'
     when quantitative and factor is null then 'unsupported unit'
     when quantitative and (num is null or not isfinite(num)) then 'invalid number'"""
                extra = """,case when quantitative then num end as result,case when quantitative then u end as unit,quantitative as is_numeric,
               case when not quantitative and lower(trim(value)) in ('positive','negative','yes','no','normal','abnormal','present','absent','detected','not detected','never smoker') then lower(trim(value)) end as category"""
            q(f"""create or replace temp table assessed as select *,case
    when repeat_no>1 then 'duplicate' when p is null then 'unknown patient'
    when (code is null and not {med}) or not regexp_full_match(code,'[0-9A-Za-z.-]{{1,32}}') then 'invalid code'
    when d is null or d<b then 'invalid date' {check} end issue from
    (select *,calendar({"date" if lab else "start"}) d,calendar(stop) e
    {", (code='4548-4' or lower(coalesce(type,'numeric'))='numeric') quantitative,try_cast(value as double)*factor num" if lab else ""}
    from ranked r left join people on patient=id {join})""")
            if lab:
                # Only otherwise acceptable, distinct measurements vote.
                # Work on normalized units so compatible conversions count together.
                q("""update assessed as a set issue='unsupported unit'
                     from (
                         select code, u as canonical
                         from assessed
                         where issue is null and quantitative
                         group by code,u
                         qualify row_number() over (
                             partition by code order by count(*) desc,u asc
                         )=1
                     ) as chosen
                     where a.code=chosen.code and a.issue is null
                       and a.quantitative and a.u<>chosen.canonical""")
            q(
                f"""create table {name} as select p,code,d+delta day_at,e+delta stop_at,years(b,d) age_at,years(b,e) stop_age {extra} from assessed where issue is null"""
            )
            q(
                "insert into audit select ?,seq,case when e<d then 'reversed stop retained' else 'invalid stop cleared' end from assessed where issue is null and (e<d or (stop is not null and e is null))",
                [name],
            )
        q(
            "insert into audit select ?,seq,issue from assessed where issue is not null",
            [name],
        )
        total, dup = q(
            "select count(*),count(*) filter(issue='duplicate') from assessed"
        ).fetchone()
        total += len(malformed)
        kept = q("select count(*) from " + name).fetchone()[0]
        reasons = dict(
            q(
                "select reason,count(*) from audit where src=? group by reason", [name]
            ).fetchall()
        )
        rejected = sum(
            v
            for k, v in reasons.items()
            if k not in ["duplicate", "reversed stop retained", "invalid stop cleared"]
        )
        if total != kept + dup + rejected:
            raise InputFailure(name, "row accounting mismatch")
        stats[name] = dict(
            total=total, accepted=kept, duplicates=dup, rejected=rejected, rules=reasons
        )
        if name == "patients":
            counters = {
                "Dates standardized": "b is not null",
                "Optional death date missing": "death is null",
            }
            stats[name]["profile"] = {
                k: q("select count(*) from people where " + v).fetchone()[0]
                for k, v in counters.items()
            }
        else:
            counters = {
                "Event ages derived": "d is not null",
                "Timestamps reduced to days": (
                    "length(date)>10" if lab else "length(start)>10"
                ),
            }
            if not lab:
                counters["Open stop dates"] = "stop is null"
            if med:
                for level in ("ingredient", "brand", "combination", "ambiguous"):
                    counters[level.title() + " mappings"] = f"confidence='{level}'"
                counters["Missing code retained"] = "code is null"
                counters.update(
                    {
                        "Ingredient mappings": "len(drug)>0",
                        "Combination prescriptions": "len(drug)>1",
                    }
                )
            if lab:
                counters.update(
                    {
                        "Numeric results": "quantitative",
                        "Non-numeric events": "not quantitative",
                        "Units standardized": "quantitative and (u<>units or factor<>1)",
                    }
                )
            stats[name]["profile"] = {
                k: q(
                    "select count(*) from assessed where issue is null and " + v
                ).fetchone()[0]
                for k, v in counters.items()
            }
        if name == "medications":
            stats[name]["profile"]["Distinct source descriptions"] = q(
                "select count(*) from drugs"
            ).fetchone()[0]
            stats[name]["profile"]["Distinct generic ingredients"] = q(
                "select count(*) from (select distinct unnest(drug) from medications)"
            ).fetchone()[0]
        if name == "observations":
            stats[name]["converted"] = q(
                "select count(*) from assessed where issue is null and quantitative and (units<>u or factor<>1)"
            ).fetchone()[0]
        if name == "observations":
            q("""create table quarantine as select p,seq ordinal,d+delta day_at,code,
              case when isfinite(try_cast(value as double)) then try_cast(value as double) end measurement,
              case when units in ('mL/min','g/L','g/dL','mg/dL','U/L','%','kg','[iU]/L','mL/min/{1.73_m2}') then units end source_unit,
              issue from assessed where issue='unsupported unit'""")
            stats[name]["profile"]["Coded categories"] = q(
                "select count(*) from observations where category is not null"
            ).fetchone()[0]
        stats[name]["profile"]["Blank lines ignored"] = blanks
        q("drop table assessed;drop table ranked;drop table src")
    q("create table ledger as select * from audit")
    return dict(
        files=stats,
        version=fingerprint.hexdigest(),
        shifted=shift,
        created=datetime.now(timezone.utc).isoformat(),
    )


def baseline(c):
    return {
        r[0]
        for r in c.execute("""with initiation as (select p,min(day_at) t,arg_min(age_at,day_at) a from medications where list_contains(drug,'metformin') group by p)
 select distinct p from initiation join conditions using(p) join observations o using(p)
 where a>=18 and conditions.code='44054006' and o.code='4548-4' and o.unit='%' and o.result>5.7 and o.day_at>t""").fetchall()
    }


def operator_report(home, meta):
    """Local administrative counts. Never mount the state directory in the API."""
    folder = home / "operator"
    folder.mkdir(mode=0o700, exist_ok=True)
    if folder.is_symlink():
        raise PermissionError("operator directory")
    if os.name == "nt":
        import subprocess

        # Use the process identity, never an input-supplied principal.
        identity = subprocess.check_output(["whoami"], text=True).strip()
        subprocess.run(
            [
                "icacls",
                str(folder),
                "/inheritance:r",
                "/grant:r",
                identity + ":(OI)(CI)F",
            ],
            check=True,
            capture_output=True,
        )
    else:
        folder.chmod(0o700)
    report = folder / (meta["version"] + ".json")
    with tempfile.NamedTemporaryFile(
        dir=folder, mode="w", encoding="utf8", delete=False
    ) as out:
        json.dump(
            dict(version=meta["version"], created=meta["created"], files=meta["files"]),
            out,
            indent=2,
        )
    os.replace(out.name, report)
    return report


def build(root, home=Path(".sieve"), shift=True):
    home.mkdir(exist_ok=True, parents=True)
    path = home / "secret.key"
    if not path.exists():
        with path.open("xb") as f:
            f.write(secrets.token_bytes(32))
    key = path.read_bytes()
    with tempfile.TemporaryDirectory(dir=home) as tmp:
        db = Path(tmp) / "clinical.duckdb"
        with duckdb.connect(str(db)) as c:
            meta = ingest(root, c, key, shift)
            answer = baseline(c)
            if answer != reference(root, token_fn(key)):
                raise ValueError("verification mismatch")
            meta["verified"] = True
            c.execute("create table metadata as select ? document", [json.dumps(meta)])
        operator_report(home, meta)
        os.replace(db, home / "clinical.duckdb")
    return meta
