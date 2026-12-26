"""Compare a pgAdmin validation export against the tested CSV import."""
import csv
from pathlib import Path

tables = Path(__file__).resolve().parents[1] / "results/tables"


def load(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        if next(reader) != ["section", "metric", "result"]:
            raise ValueError("Export the complete data_validation.sql grid with CSV headers")
        result = {}
        for section, key, value in reader:
            if (section, key) in result:
                raise ValueError(f"Repeated result: {section} {key}")
            result[section, key] = value
        return result


def compare(reference, actual):
    for k in sorted(reference.keys() | actual.keys()):
        if reference.get(k) != actual.get(k):
            yield k, reference.get(k), actual.get(k)


if __name__ == "__main__":
    expected = load(tables / "phase1_reference/validation.csv")
    observed = load(tables / "existing_validation.csv")
    differences = list(compare(expected, observed))
    for (section, name), ref, found in differences:
        print(section, name, "reference:", ref, "existing:", found)
    if differences:
        raise SystemExit("Review differences before installing views. Constraints can differ even when rows match.")
    print("Validation metrics, column definitions, listed constraints and fingerprint agree.")
