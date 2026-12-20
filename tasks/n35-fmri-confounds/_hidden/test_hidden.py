"""Score against frozen selections from the synthetic acquisition model."""

import csv
import hashlib
import json
import tempfile
import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np

from confounds import select_confounds


def table(path):
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.reader(stream, delimiter="\t")
        names = next(reader)
        return dict(zip(names, zip(*reader), strict=True))


def check(case, tsv, sidecar, columns, seq):
    expected = case["expected"]
    try:
        # Both documented path types occur. Paths are supplied by the caller.
        args = (tsv, sidecar) if seq % 2 else (str(tsv), str(sidecar))
        result = select_confounds(*args, case["strategy"])
    except ValueError as exc:
        if expected is None:
            return
        raise AssertionError(f"unexpected ValueError ({exc})") from exc
    if expected is None:
        raise AssertionError("expected ValueError")
    if not isinstance(result, tuple) or len(result) != 3:
        raise AssertionError("expected (matrix, names, sample_mask)")
    matrix, names, mask = result
    wanted, rows = expected
    if not isinstance(names, list) or names != wanted:
        raise AssertionError("incorrect column names or order")
    if not isinstance(mask, np.ndarray) or mask.dtype.kind not in "iu" or not np.array_equal(mask, rows):
        raise AssertionError("incorrect sample mask")
    if not isinstance(matrix, np.ndarray) or matrix.dtype.kind != "f" or matrix.dtype.itemsize != 8:
        raise AssertionError("expected a float64 matrix")
    if matrix.shape != (len(rows), len(names)):
        raise AssertionError(f"incorrect matrix shape {matrix.shape}")
    for j, name in enumerate(wanted):
        if name.startswith("scrub_"):
            expected_values = mask == int(name[6:])
        else:
            values = columns[name]
            # Successful fixtures can only select n/a where the contract fills zero.
            expected_values = np.array([0.0 if values[i] == "n/a" else float(values[i]) for i in rows])
        if not np.allclose(matrix[:, j], expected_values, rtol=0, atol=1e-10):
            raise AssertionError(f"wrong values in {name}")


def score():
    errors = defaultdict(list)
    totals = defaultdict(int)
    with tempfile.TemporaryDirectory(prefix="reading-", dir=".") as scratch, zipfile.ZipFile("runs.zip") as archive:
        root = Path(scratch)
        manifest = json.loads(archive.read("cases.json"))
        for name, digest in manifest["visible_sha256"].items():
            key = "supplied-data"
            totals[key] += 1
            path = Path(name)
            if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                errors[key].append(f"{path.name} missing or changed")

        tables = {}
        for seq, case in enumerate(manifest["cases"]):
            stem = case["stem"]
            if stem not in tables:
                for ext in (".tsv", ".json"):
                    archive.extract(stem + ext, root)
                tables[stem] = table(root / (stem + ".tsv"))
            group = case["group"]
            totals[group] += 1
            try:
                check(case, root / (stem + ".tsv"), root / (stem + ".json"), tables[stem], seq)
            except Exception as exc:
                errors[group].append(f"case {seq} {case['label']}: {type(exc).__name__} {exc}")

    for group, count in totals.items():
        failures = errors[group]
        print(f"{group}: {count-len(failures)}/{count} passed")
        for message in failures[:2]:
            print(f"  FAIL {message}")
    failed = [group for group in totals if errors[group]]
    if failed:
        print("failed checks: " + ", ".join(failed))
        raise SystemExit(1)
    print(f"{sum(totals.values())} checks: ALL PASS")


if __name__ == "__main__":
    score()
