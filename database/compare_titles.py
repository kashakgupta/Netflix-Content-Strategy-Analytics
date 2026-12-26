"""Compare the pgAdmin JSON-in-CSV export with the original, keyed by show_id."""
import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def compare(source, export):
    reader = csv.DictReader(source)
    columns = set(reader.fieldnames)
    expected = {}
    for row in reader:
        key = row["show_id"]
        if not key or key in expected or None in row or None in row.values():
            raise ValueError(f"Invalid source record at line {reader.line_num}")
        expected[key] = row
    records = csv.DictReader(export)
    if records.fieldnames != ["show_id", "record"]:
        raise ValueError("Expected the full export_existing.sql result with headers")
    seen = set()
    for item in records:
        key = item["show_id"]
        actual = json.loads(item["record"])
        if not key or key in seen or actual["show_id"] != key:
            raise ValueError(f"Invalid or duplicate exported ID at line {records.line_num}")
        seen.add(key)
        actual["cast"] = actual.pop("casts")
        if set(actual) != columns:
            raise ValueError(f"Unexpected column differences: {columns ^ set(actual)}")
        if key not in expected:
            yield key, "*", "extra ID"
            continue
        for field, value in expected[key].items():
            found = "" if actual[field] is None else str(actual[field])
            if value == found:
                continue
            if value.replace("\r\n", "\n") == found.replace("\r\n", "\n"):
                reason = "line endings"
            elif value.strip() == found.strip():
                reason = "outer whitespace"
            else:
                reason = "different value"
            yield key, field, reason
    for key in sorted(expected.keys() - seen):
        yield key, "*", "missing ID"


if __name__ == "__main__":
    with (ROOT / "data/raw/netflix_titles.csv").open(encoding="utf-8-sig", newline="") as src, (
        ROOT / "results/tables/existing_titles.csv"
    ).open(encoding="utf-8-sig", newline="") as db:
        differences = list(compare(src, db))
    for field_reason, count in Counter(d[1:] for d in differences).most_common():
        print(*field_reason, count)
    if differences:
        print("First differences:", differences[:10])
        raise SystemExit(f"{len({d[0] for d in differences})} IDs need review")
    print("All IDs and fields agree after cast mapping and null/empty normalization.")
