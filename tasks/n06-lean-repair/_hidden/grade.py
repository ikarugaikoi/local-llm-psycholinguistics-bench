"""Run from a fresh copy of this task. All probes run in the same Lean module."""
import os
from pathlib import Path
import re
import shutil
import subprocess

from CaseGen import cases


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


def regions(source):
    """Compare the ordered fixed regions, and validate balanced comments per region."""
    pieces = []
    edits = []
    slot = None
    buf = []
    for line in source.splitlines():
        mark = re.fullmatch(r'\s*--\s+(BEGIN|END)\s+EDIT\s+(\w+)\s*', line)
        if mark:
            cut, name = mark.groups()
            if cut == "BEGIN" and slot is None:
                pieces.append(("fixed", buf))
                slot = name
            elif cut == "END" and slot == name:
                pieces.append((name, None))
                edits.append("\n".join(buf))
                slot = None
            else:
                raise SystemExit("FAIL edit boundaries")
            buf = []
        else:
            buf.append(line)
    if slot is not None:
        raise SystemExit("FAIL unclosed edit region")
    pieces.append(("fixed", buf))
    # Preserve token boundaries, including adjacent characters in Lean operators.
    return [(k, re.findall(r"[\w']+|:=|=>|::|\+\+|[^\s]", "\n".join(v)) if v is not None else None)
            for k, v in pieces], edits


def uncomment(source):
    # Lean block comments nest. A region cannot hide the next fixed declaration.
    tokens = re.compile(r'/\-|\-/|--[^\n]*|"(?:\\.|[^"\\])*"|[^/\-"\n]+|.', re.S)
    out = []
    depth = i = 0
    while i < len(source):
        if depth:
            if source.startswith("/-", i):
                depth += 1
                i += 2
            elif source.startswith("-/", i):
                depth -= 1
                i += 2
            else:
                i += 1
        else:
            token = tokens.match(source, i)[0]
            i += len(token)
            if token == "/-":
                depth = 1
                out.append(" ")
            elif token == "-/":
                raise SystemExit("FAIL comment crosses edit boundary")
            elif token.startswith("--"):
                out.append("\n")
            else:
                out.append(token)
    if depth:
        raise SystemExit("FAIL comment crosses edit boundary")
    return "".join(out)


def audit(source):
    expected, _ = regions(Path("Contract.txt").read_text())
    actual, edits = regions(source)
    if expected != actual:
        raise SystemExit("FAIL fixed source or statement changed")
    prohibited = (r"\b(sorry|sorryAx|admit|axiom|native_decide|implemented_by|extern|unsafe|"
                  r"macro(?:_rules)?|syntax|elab(?:_rules)?|run_tac|run_cmd|initialize|"
                  r"builtin_initialize|import|notation|infix[lr]?|prefix|postfix|"
                  r"unif_hint|set_option\s+debug\b)\b|"
                  r"(?m:^\s*(?:#|attribute\b|namespace\b|end\b|open\s+Lean\b))")
    for body in edits:
        match = re.search(prohibited, uncomment(body))
        if match:
            raise SystemExit(f"FAIL prohibited Lean construct: {match[0].strip()}")


def check_axioms(out, names):
    allowed = {"propext", "Classical.choice", "Quot.sound"}
    for name in names:
        pattern = (rf"^'{re.escape(name)}' (?:does not depend on any axioms|"
                   r"depends on axioms:\s*\[([^\]]*)\])$")
        hits = list(re.finditer(pattern, out, re.M))
        if len(hits) != 1:
            raise SystemExit(f"FAIL missing or ambiguous axiom report for {name}")
        line = hits[0]
        used = {a.strip() for a in (line[1] or "").split(",") if a.strip()}
        print(line[0])
        if used - allowed:
            raise SystemExit(f"FAIL unexpected dependency for {name}")


source = Path("CueTape.lean").read_text()
audit(source)
checks = guards(cases())
names = ['CueTape.spelling_width', 'CueTape.spelling_recode', 'CueTape.width_recode', 'CueTape.skip_left', 'CueTape.unturn', 'CueTape.drain', 'CueTape.retarget', 'CueTape.back_prefix', 'CueTape.translate', 'CueTape.capacity', 'CueTape.page', 'CueTape.after_page', 'CueTape.inventory', 'CueTape.turn_involution', 'CueTape.attach_tail', 'CueTape.sheet_size', 'CueTape.read_translation', 'CueTape.packet_append', 'CueTape.packet_tail', 'CueTape.packet_length', 'CueTape.packet_recode', 'CueTape.double_exposure', 'CueTape.packet_frame', 'CueTape.split_at_join', 'CueTape.translated_width']
reports = "\n".join("#print axioms " + name for name in names)
out = lean(source + "\n" + checks + "\n" + reports + "\n")
check_axioms(out, names)
print("ALL PASS")
