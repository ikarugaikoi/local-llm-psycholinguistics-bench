"""Serialize a *checked* run in the local FSL EV convention."""
import csv
import sys
from decimal import Decimal
from pathlib import Path


def export(subject, run):
    source = Path("bids", subject, "func", f"{subject}_task-naming_{run}_events.tsv")
    with source.open(encoding="utf-8", newline="") as f:
        events = list(csv.DictReader(f, delimiter="\t"))
    folder = Path("design/evs", subject, run)
    folder.mkdir(parents=True, exist_ok=True)
    for condition in ("word", "picture"):
        selected = sorted((r for r in events if r["trial_type"] == condition),
                          key=lambda r: Decimal(r["onset"]))
        with (folder / f"{condition}.txt").open("w", encoding="utf-8") as dst:
            for r in selected:
                dst.write(f"{Decimal(r['onset']):.3f}\t{Decimal(r['duration']):.3f}\t1\n")
    print(f"{subject} {run}: wrote word.txt and picture.txt")


if __name__ == "__main__":
    export(*sys.argv[1:])
