"""Compile the submitted module and inspect its exported kernel declarations."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parent
VISIBLE = ("stops_length", "widths_stops", "owner_empty_span", "packets_head")
ALLOWED = {"propext", "Classical.choice", "Quot.sound"}


def run_lean(work, *arguments):
    lean = shutil.which("lean") or str(Path.home() / ".elan/bin/lean")
    env = dict(os.environ, LEAN_PATH=str(work), ELAN_TOOLCHAIN="leanprover/lean4:v4.36.0")
    result = subprocess.run([lean, *arguments], cwd=work, env=env, timeout=90,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if result.returncode:
        raise ValueError(result.stdout.strip() or f"Lean exited {result.returncode}")
    return result.stdout


def inspect_axioms(names, report):
    # Match each complete Lean report, including a pretty-printed multiline list.
    pattern = (r"^'ReadingTrace\.(\w+)' (?:does not depend on any axioms|"
               r"depends on axioms:\s*\[([^\]]*)\])[ \t]*$")
    seen = set()
    failures = []
    for match in re.finditer(pattern, report, re.MULTILINE):
        name, raw = match.groups()
        dependencies = {a.strip() for a in (raw or "").split(",") if a.strip()}
        if name in seen or name not in names:
            failures.append(f"unexpected report for {name}")
        seen.add(name)
        if extra := dependencies - ALLOWED:
            failures.append(f"{name} uses {', '.join(sorted(extra))}")
    failures.extend(f"no axiom report for {name}" for name in names if name not in seen)
    if failures:
        raise ValueError("\n".join(failures))


def verify(names, expected_types="", guard_files=()):
    try:
        # Compile and import only the submitted source and our own audit.
        with tempfile.TemporaryDirectory(prefix=".trace-", dir=ROOT) as tmp:
            work = Path(tmp)
            shutil.copyfile(ROOT / "Trace.lean", work / "Trace.lean")
            for filename in guard_files:
                shutil.copyfile(ROOT / filename, work / filename)
            if guard_files:
                print(run_lean(work, "CheckSource.lean").strip())
            run_lean(work, "-o", "Trace.olean", "Trace.lean")
            commands = [f"#print axioms ReadingTrace.{name}" for name in names]
            audit = "\n".join(["import Trace", expected_types, *commands]) + "\n"
            (work / "Audit.lean").write_text(audit)
            report = run_lean(work, "Audit.lean")
            print(report.strip())
            inspect_axioms(names, report)
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        raise SystemExit(f"FAIL {error}") from None
    print("ALL PASS")


if __name__ == "__main__":
    verify(VISIBLE)
