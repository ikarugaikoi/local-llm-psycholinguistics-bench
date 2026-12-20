"""Numerical checks for submitted products and a clean rebuild on a changed export."""
import csv
import io
import hashlib
import json
import math
import os
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

CFG = json.loads(Path("grading.json").read_text())
GOLD = Path("expected.zip").resolve()


def csv_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_rows(path, rows):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def perturb(root, task):
    if task == 1:
        p = root / "data/processed/targets.csv"
        write_rows(p, [r for r in csv_rows(p) if r["reader"] not in {"R13", "R20"} and r["item"] != "P016"])
    elif task == 2:
        p = root / "data/raw/region-export.csv"
        rows = csv_rows(p)
        for r in rows:
            if int(r["passage"][1:]) % 3 == 1:
                r["boundary.target"] = str(int(r["boundary.target"]) + 1)
        write_rows(p, rows[::-1])
    else:
        p = root / "data/raw/decisions.csv"
        rows = csv_rows(p)
        for r in rows[:50]:
            rows.append(dict(r, revision=str(20 + len(rows)),
                             decision="exclude" if r["decision"] == "retain" else "retain"))
        write_rows(p, rows[::-1])


def compare(root, case, rel):
    keys = CFG["products"][rel]
    try:
        with zipfile.ZipFile(GOLD) as z:
            raw = z.read(case + "/" + rel).decode()
        expected = list(csv.DictReader(io.StringIO(raw)))
        got = csv_rows(root / rel)
        if len(got) != len(expected) or not got:
            return False, f"{rel} has {len(got)} rows, expected {len(expected)}"
        if set(got[0]) != set(expected[0]):
            return False, f"{rel} columns differ"
        def index(rows):
            return {tuple(r[k] for k in keys): r for r in rows}
        have, want = index(got), index(expected)
        if len(have) != len(got) or have.keys() != want.keys():
            return False, f"{rel} has missing, duplicate or unexpected identifiers"
        counts = {"N", "readers", "items", "n_region", "n_passage", "n_obs", "window_ms", "rt_ms", "rt_ms_head", "rt_ms_tail", "dwell_ms"}
        for key, a in want.items():
            b = have[key]
            for col in a:
                if a[col] == b[col]:
                    continue
                if col in keys:
                    return False, f"{rel} identifier {key}"
                try:
                    v, actual = float(a[col]), float(b[col])
                    if col in counts:
                        same = actual == v
                    elif CFG["number"] == 1:
                        same = math.isclose(actual, v, rel_tol=5e-4, abs_tol=1e-10)
                    else:
                        same = math.isclose(actual, v, rel_tol=2e-6, abs_tol=2e-6)
                except (TypeError, ValueError):
                    same = False
                if not same:
                    return False, f"{rel} {key} {col} disagrees"
        return True, f"{rel} {len(got)} rows"
    except (OSError, ValueError, csv.Error, KeyError, TypeError) as e:
        return False, f"{rel} unavailable or malformed ({type(e).__name__})"


def snapshot(wd):
    # A rerunnable fix must also leave the next export and signed records intact.
    paths = set(CFG["protected"]) | set(CFG["appendable"])
    paths.update(str(p.relative_to(wd)) for p in (wd / "data/raw").rglob("*") if p.is_file())
    return {s: hashlib.sha256((wd/s).read_bytes()).digest() if (wd/s).is_file() else None
            for s in paths}


def rebuild(report):
    # Start without any derived products, preserving the submitted scripts and helpers.
    with tempfile.TemporaryDirectory(prefix=".rerun-", dir=".") as tmp:
        wd = Path(tmp).resolve()
        skip = {wd.name, "_claude_output.txt", "__pycache__", ".git", *CFG["hidden_files"]}
        shutil.copytree(".", wd, ignore=lambda p, names: set(names) & skip, dirs_exist_ok=True)
        for rel in CFG["products"]:
            p = wd / rel
            if p.is_file() or p.is_symlink():
                p.unlink()
            p.parent.mkdir(parents=True, exist_ok=True)
        perturb(wd, CFG["number"])
        before = snapshot(wd)
        env = dict(os.environ, TMPDIR=str(wd), OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
        for stage in CFG["stages"]:
            try:
                proc = subprocess.run(["Rscript", "--vanilla", stage], cwd=wd, env=env,
                                      text=True, capture_output=True, timeout=30)
            except subprocess.TimeoutExpired:
                return False, f"{stage} timed out"
            after = snapshot(wd)
            if before != after:
                changed = sorted(p for p in before.keys() | after.keys() if before.get(p) != after.get(p))
                report("replay_scope", False, "pipeline changed " + ", ".join(changed[:3]))
                return False, f"{stage} altered protected records"
            if proc.returncode:
                return False, f"{stage} exited {proc.returncode}"
        for rel in CFG["products"]:
            ok, detail = compare(wd, "changed", rel)
            if not ok:
                return ok, detail
        return True, "rebuilt all products from the modified input"


def product_checks(report):
    for rel in CFG["products"]:
        report("saved_" + Path(rel).stem, *compare(Path("."), "release", rel))
    try:
        report("pipeline", *rebuild(report))
    except (OSError, KeyError, ValueError, csv.Error, TypeError) as e:
        report("pipeline", False, f"invalid project input ({type(e).__name__})")
