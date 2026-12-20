"""Coding benchmark driver for the 12-10 bench (meta-driven tasks; same prompt and 20-min cap as 11-13).

usage: python3 -I bench_driver.py LABEL=MODEL_ID [LABEL=MODEL_ID ...] [--rounds 3] [--deadline HH:MM]
Runs round 1 for every model, then round 2, ... ; within a round the model order alternates.
Each (model, round, task) result goes to results/<label>-r<N>-<task>.json. Restores Flash-Next at the end.
"""
import os
import datetime as dt
import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
H = Path.home()
OMLX_PY = os.environ.get("OMLX_PYTHON", "python3")   # Python of your oMLX install
KEY = os.environ["OMLX_API_KEY"]   # your oMLX server API key
FN = "Qwen3.8-Flash-Next-GSQ-RCO-IQ3_S"
ALL_TASKS = sorted((p.stem for p in (HERE / "meta").glob("*.json")), key=lambda t: (t[0], int(t[1:].split("-")[0])))
TASKS = [t for t in ALL_TASKS if t.startswith("n")]          # default: the new 12-10 set
args = [a for a in sys.argv[1:]]
if "--tasks" in args:  # e.g. --tasks t12,n05  or  --tasks all / old / new
    spec = args[args.index("--tasks") + 1]
    if spec in ("all", "old", "new", "deleg"):
        TASKS = {"all": ALL_TASKS, "old": [t for t in ALL_TASKS if t.startswith("t")], "new": [t for t in ALL_TASKS if t.startswith("n")],
                 "deleg": [t for t in ALL_TASKS if t.startswith("d")]}[spec]
    else:
        want = set(spec.split(","))
        TASKS = [t for t in ALL_TASKS if t.split("-")[0] in want]
ROUNDS = int(args[args.index("--rounds") + 1]) if "--rounds" in args else 3
DEADLINE = None
if "--deadline" in args:
    hh, mm = map(int, args[args.index("--deadline") + 1].split(":"))
    now = dt.datetime.now()
    DEADLINE = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if DEADLINE < now:
        DEADLINE += dt.timedelta(days=1)
MODELS = [tuple(a.split("=", 1)) for a in args if "=" in a]
LOG = HERE / "driver.log"


def log(msg):
    line = f"{dt.datetime.now():%m-%d %H:%M:%S} {msg}"
    with LOG.open("a") as f:
        f.write(line + "\n")
    print(line, flush=True)


def api(method, path, timeout=900):
    req = urllib.request.Request("http://127.0.0.1:8000" + path, method=method, headers={"Authorization": "Bearer " + KEY})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read() or b"{}")


def loaded():
    return [m["id"] for m in api("GET", "/admin/api/activity", 10)["active_models"]["models"]]


def switch_to(model):
    for m in loaded():
        if m != model:
            try:
                api("POST", f"/admin/api/models/{m}/unload", 300)
                log(f"unloaded {m}")
            except Exception as e:
                log(f"unload {m} failed: {e!r}")
    time.sleep(3)
    if model in loaded():
        return True
    t = time.time()
    try:
        api("POST", f"/admin/api/models/{model}/load", 1800)
        log(f"loaded {model} in {time.time() - t:.1f}s")
        return True
    except Exception as e:
        log(f"load {model} failed: {e!r}")
        return False


# --plan t10*3,t3*2 runs only those tasks, task by task in the order given (each task's rounds back to back)
PLAN = None
if "--plan" in args:
    PLAN = []
    for item in args[args.index("--plan") + 1].split(","):
        prefix, n = item.split("*")
        task = next(t for t in ALL_TASKS if t.split("-")[0] == prefix)
        PLAN += [(rnd, task) for rnd in range(1, int(n) + 1)]


def run_one(label, model, rnd, task):
    """Run one task; returns False once the deadline has passed."""
    if DEADLINE and dt.datetime.now() > DEADLINE:
        log(f"deadline reached before {label} r{rnd} {task}")
        return False
    out = HERE / "results" / f"{label}-r{rnd}-{task}.json"
    if out.exists():
        return True
    r = subprocess.run([sys.executable, "-I", str(HERE / "run_bench.py"), f"{label}-r{rnd}", model, task],
                       capture_output=True, text=True)
    tail = [l for l in r.stdout.splitlines() if l.startswith("{")]
    log(f"{label} r{rnd} {task}: {tail[-1][:400] if tail else (r.stdout[-300:] + r.stderr[-300:])}")
    res = HERE / "results" / f"{label}-r{rnd}.json"
    if res.exists():
        out.write_text(res.read_text())
    return True


log(f"=== driver start: {MODELS} rounds={ROUNDS} plan={PLAN} deadline={DEADLINE} ===")
stop = False
if PLAN:
    for label, model in MODELS:
        if stop or not switch_to(model):
            continue
        for rnd, task in PLAN:
            if not run_one(label, model, rnd, task):
                stop = True
                break
else:
    for rnd in range(1, ROUNDS + 1):
        k = (rnd - 1) % len(MODELS); order = MODELS[k:] + MODELS[:k]   # rotation: ABC, BCA, CAB (2 models: AB, BA)
        for label, model in order:
            if stop:
                break
            log(f"--- round {rnd}: {label} ---")
            if not switch_to(model):
                continue
            for task in TASKS:
                if not run_one(label, model, rnd, task):
                    stop = True
                    break
log("restoring Flash-Next")
switch_to(FN)
log("=== driver end ===")
