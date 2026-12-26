"""Generate a private, one-time pgAdmin installer for the verified legacy import."""
import csv
import json
import re
from pathlib import Path

DB = Path(__file__).resolve().parent
ROOT = DB.parent
TABLES = ROOT / "results/tables"
FIELDS = ("title", "director", "casts", "description")


def literal(value):
    return "NULL" if value is None else "'" + value.replace("'", "''") + "'"


def corrections():
    with (ROOT / "data/raw/netflix_titles.csv").open(encoding="utf-8-sig", newline="") as f:
        source = {}
        for row in csv.DictReader(f):
            row["casts"] = row.pop("cast")
            if row["show_id"] in source:
                raise ValueError("Duplicate CSV identifier")
            source[row["show_id"]] = row
    fixes = []
    quotes = 0
    with (TABLES / "existing_titles.csv").open(encoding="utf-8-sig", newline="") as f:
        for item in csv.DictReader(f):
            key = item["show_id"]
            actual = json.loads(item["record"])
            original = source.pop(key)
            if actual.keys() != original.keys():
                raise ValueError("Unexpected schema")
            changes = {}
            for field, value in original.items():
                found = "" if actual[field] is None else str(actual[field])
                if found == value:
                    continue
                if field not in FIELDS or value.replace('"', '') != found:
                    raise ValueError(f"Unexplained difference in {key} {field}")
                quotes += len(value) - len(found)
                changes[field] = value
            if changes:
                values = [key] + [changes.get(k) for k in FIELDS]
                fixes.append("(" + ",".join(map(literal, values)) + ")")
    if source or not fixes:
        raise ValueError("Missing records or no corrections required")
    print(len(fixes), "affected titles,", quotes, "quotes restored")
    return ",\n".join(fixes)


def build():
    validation = (DB / "data_validation.sql").read_text(encoding="utf8")
    with (TABLES / "phase1_reference/validation.csv").open(encoding="utf8") as f:
        expected = next(r["result"] for r in csv.DictReader(f) if r["metric"] == "fingerprint")
    choices = {k: f"""CASE WHEN t.{k} = replace(c.{k}, '"', '') THEN c.{k}
                       ELSE t.{k} END AS {k}""" for k in FIELDS}
    corrected = f"""
SET LOCAL standard_conforming_strings = on;
-- Only supply CSV values when the original field matches after removing quotes.
CREATE VIEW netflix_bi.source_titles AS
SELECT t.show_id,t.type,{choices['title']},{choices['director']},{choices['casts']},
 t.country,t.date_added,t.release_year,t.rating,t.duration,t.listed_in,{choices['description']}
FROM public.netflix_titles t LEFT JOIN (VALUES
{corrections()}
) c(show_id,title,director,casts,description) ON c.show_id=t.show_id;
"""
    check = validation.replace("public.netflix_titles t", "netflix_bi.source_titles t")
    check = check.split("SELECT * FROM checks ORDER BY")[0]
    views = (DB / "views.sql").read_text(encoding="utf8")
    views = views.replace("FROM public.netflix_titles;", "FROM netflix_bi.source_titles;")
    views = views.replace("CREATE SCHEMA netflix_bi;", "CREATE SCHEMA netflix_bi;" + corrected)
    parts = re.split(r"^-- report: (\w+)\n", (DB / "business_queries.sql").read_text(encoding="utf8"), flags=re.M)
    counts = "\nUNION ALL\n".join(
        f"SELECT '{name}' AS report, count(*) AS n FROM (\n{query.strip().removesuffix(';')}\n) q"
        for name, query in zip(parts[1::2], parts[2::2])
    )
    verify = f"""
DO $verify$
DECLARE actual text; passed integer;
BEGIN
{check}
SELECT fingerprint INTO actual FROM profile;
IF actual IS DISTINCT FROM {literal(expected)} THEN
 RAISE EXCEPTION 'Corrected data differs from CSV. Roll back this transaction.';
END IF;
SELECT count(*) INTO passed FROM (
{counts}
) reports WHERE n > 0;
IF passed <> {len(parts[1::2])} THEN RAISE EXCEPTION 'Empty report detected'; END IF;
END $verify$;
COMMIT;
SELECT current_database() AS database_name, s.*,
 (SELECT count(*) FROM information_schema.views WHERE table_schema='netflix_bi') AS views,
 {len(parts[1::2])} AS reports_checked, 'CSV fingerprint matched' AS verification
FROM netflix_bi.summary s;
"""
    (DB / "install_existing.sql").write_text(views.replace("COMMIT;", verify), encoding="utf8")


if __name__ == "__main__":
    build()
