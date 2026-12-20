"""Build the fixation release from exports and study settings, from the project root."""
import csv
import json
from collections import Counter
from pathlib import Path


def write_rows(name, fields, rows):
    with Path("derived", name).open("w", encoding="utf-8", newline="") as dest:
        out = csv.writer(dest, delimiter="\t", lineterminator="\n")
        out.writerow(fields)
        out.writerows(rows)


def main():
    policy = json.loads(Path("study/settings.json").read_text())
    examined = Counter()
    retained = []
    kept = Counter()
    dwell = Counter()
    fields = ["subject", "trial", "event", "condition", "duration_ms"]
    for path in sorted(Path("raw").glob("*.tsv")):
        with path.open(encoding="utf-8", newline="") as source:
            for row in csv.DictReader(source, delimiter="\t"):
                if (row["phase"] != policy["phase"] or row["kind"] != "fixation"
                        or row["tracking"] != policy["tracking"]):
                    continue
                key = row["subject"], row["condition"]
                examined[key] += 1
                duration = int(row["duration_ms"])
                if duration < policy["min_fix_ms"]:
                    continue
                dwell[key] += duration
                kept[key] += 1
                retained.append([row[field] for field in fields])
    write_rows("kept.tsv", fields, retained)
    write_rows("by_subject.tsv", ["subject", "condition", "eligible", "short", "retained", "total_ms"],
               [(*key, n, n - kept[key], kept[key], dwell[key]) for key, n in sorted(examined.items())])
    print(f"{sum(examined.values())} eligible, {len(retained)} retained")


if __name__ == "__main__":
    main()
