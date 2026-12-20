"""Score the converter as a CLI. asc_cases.json is copied in by the harness."""

import csv
import hashlib
import itertools
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PUBLIC_SHA = "f76035d0d6410c2db9d3759ace0f4967ac9ceacb00a5b8f92b38b16f1b88bd7f"
HEADER = "trial eye start_ms end_ms duration_ms x y line drift_px near_blink".split()


def mismatch(want, got):
    for n, (expected, actual) in enumerate(itertools.zip_longest(want, got)):
        if expected != actual:
            return f"row {n} expected {str(expected)[:140]}, got {str(actual)[:140]}"
    return None


def run_export(case):
    with TemporaryDirectory(dir=HERE) as name:
        work = Path(name)
        source = work / "生 data.asc"
        source.write_bytes(case["asc"].encode("utf-8"))
        cwd = work / "reports"
        cwd.mkdir()
        output = cwd / "fixations.csv"
        output.write_text("obsolete report\n", encoding="utf-8")
        result = subprocess.run([sys.executable, "-S", str(HERE / "asc_report.py"), str(source)],
                                cwd=cwd, capture_output=True)
        if result.returncode:
            detail = (result.stderr or result.stdout).decode("utf-8", errors="replace").splitlines()
            return f"CLI exited {result.returncode}, {(detail[-1] if detail else 'no diagnostic')[:140]}"
        try:
            with output.open(encoding="utf-8", newline="") as f:
                return mismatch([HEADER, *case["rows"]], csv.reader(f, strict=True))
        except (OSError, UnicodeError, csv.Error) as exc:
            return f"invalid report ({type(exc).__name__})"


def main():
    recording = HERE / "reading.asc"
    if not recording.is_file() or hashlib.sha256(recording.read_bytes()).hexdigest() != PUBLIC_SHA:
        raise SystemExit("FAIL public recording missing or changed")
    cases = json.loads((HERE / "asc_cases.json").read_text(encoding="utf-8"))
    failed = []
    for group, members in itertools.groupby(cases, key=lambda c: c["group"]):
        total = bad = 0
        first = ""
        for case in members:
            total += 1
            problem = run_export(case)
            if problem:
                bad += 1
                if not first:
                    first = f"{case['name']}: {problem}"
        if bad:
            failed.append(group)
            print(f"FAIL {group} ({bad}/{total}): {first}")
        else:
            print(f"PASS {group} ({total})")
    if failed:
        print("FAILED GROUPS " + ", ".join(failed))
        raise SystemExit(1)
    print(f"ALL PASS ({len(cases)} exports)")


if __name__ == "__main__":
    main()
