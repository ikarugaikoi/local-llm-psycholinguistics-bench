"""Run from a fresh copy of this task. All probes run in the same Lean module."""
import os
from pathlib import Path
import re
import shutil
import subprocess


def lean(source):
    exe = shutil.which("lean") or str(Path.home() / ".elan/bin/lean")
    env = dict(os.environ, ELAN_TOOLCHAIN="leanprover/lean4:v4.36.0", LEAN_PATH="")
    run = subprocess.run([exe, "--stdin"], input=source, text=True,
                         capture_output=True, env=env, timeout=100)
    out = run.stdout + run.stderr
    if run.returncode:
        lines = source.splitlines()
        failures = {}
        probes = {}
        for match in re.finditer(r"^<stdin>:(\d+):\d+: error: ([^\n]*)", out, re.M):
            pos = int(match[1])
            label = lines[pos - 1].strip() if pos <= len(lines) else ""
            probe = re.search(r" -- (\w+)\[(\d+)\]$", label)
            if label.startswith("#guard ") and probe:
                probes.setdefault(probe[1], []).append(probe[2])
            else:
                preceding = "\n".join(lines[:pos])
                slots = re.findall(r"^-- BEGIN EDIT (\w+)$", preceding, re.M)
                label = slots[-1] if slots else f"line {pos}"
                failures.setdefault(label, match[2])
        labels = list(failures) + [
            f"{group} ({len(indices)} failed, first case {indices[0]})"
            for group, indices in probes.items()
        ]
        if labels:
            print("FAIL " + ", ".join(labels))
        # Include the first compiler diagnostic for a concrete debugging lead.
        first = re.search(r"^<stdin>:\d+:\d+: error: .*?(?=^<stdin>:|\Z)", out, re.M | re.S)
        print((first[0] if first else out).strip()[:1200])
        raise SystemExit(1)
    return out


def guards(groups):
    return "\n".join(
        f"#guard {case} -- {group}[{i}]"
        for group, cases in groups.items() for i, case in enumerate(cases)
    )


def visible_groups():
    return {"closedDiscourse": [
        "(infer [] (.name 3) == some .entity)",
        "(infer [] (.var 2) == none)",
        "(infer [] (.pack 7 (.name 4) (.cite 7 4)) == some (.sigma 7))",
        "(infer [] (.snd (.pack 7 (.name 4) (.cite 7 4))) == some (.fact 7 (.name 4)))",
        "(infer [] (.pack 7 (.name 5) (.cite 7 4)) == none)",
    ]}


source = Path("Discourse.lean").read_text()
checks = "open Discourse\n" + guards(visible_groups())
out = lean(source + "\n" + checks + "\n")
if "declaration uses 'sorry'" in out:
    raise SystemExit("FAIL unfinished proof")
print("ALL PASS")
