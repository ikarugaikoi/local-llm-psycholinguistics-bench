"""Run from the task directory with python3 test_visible.py."""

import csv
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
HEADER = "trial,eye,start_ms,end_ms,duration_ms,x,y,line,drift_px,near_blink"
READING = """青空01,L,0,61,62,140.0,111.0,1,11,0
青空01,L,71,204,134,315.5,111.0,1,11,1
青空01,L,240,300,61,110.0,151.0,2,11,0
青空01,L,305,382,78,260.0,151.0,2,11,0
雨02,R,0,25,26,91.0,196.0,1,-4,0
雨02,R,30,60,31,127.0,196.0,1,-4,0"""


def check(name, recording, expected):
    with TemporaryDirectory(dir=HERE) as temp:
        work = Path(temp)
        src = work / "source.asc"
        src.write_text(recording, encoding="utf-8")
        result = subprocess.run([sys.executable, str(HERE / "asc_report.py"), src.name],
                                cwd=work, capture_output=True, text=True)
        if result.returncode:
            detail = (result.stderr or result.stdout).strip().splitlines()
            return f"CLI exited {result.returncode}, {detail[-1] if detail else 'no diagnostic'}"
        try:
            with (work / "fixations.csv").open(encoding="utf-8", newline="") as f:
                actual = list(csv.reader(f))
        except (OSError, ValueError, csv.Error) as exc:
            return f"unreadable report ({type(exc).__name__})"
        want = list(csv.reader((HEADER + "\n" + expected).splitlines()))
        if actual != want:
            return f"expected {want[1:]}, got {actual[:8]}"
    return None


def main():
    cases = [
        ("reading session", (HERE / "reading.asc").read_text(encoding="utf-8"), READING),
        ("cancelled page", "MSG 40 TRIALID 春\nMSG 50 DISPLAY_ON 200\n"
         "EFIX L 51 55 5 80 201 0\nMSG 90 TRIAL_RESULT 1\n", ""),
    ]
    failures = 0
    for name, recording, expected in cases:
        error = check(name, recording, expected)
        if error:
            failures += 1
            print(f"FAIL {name}: {error}")
    if failures:
        raise SystemExit(1)
    print("ALL PASS")


if __name__ == "__main__":
    main()
