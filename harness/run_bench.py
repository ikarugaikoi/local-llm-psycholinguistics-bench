"""Run tasks through Claude Code on one local oMLX model, then score with visible + hidden tests (meta-driven).

usage: python3 run_bench.py LABEL MODEL_ID [TASK ...]
Task definitions: meta/<task>.json (visible_cmd, hidden_cmd, visible_test_files, allowed_bash, needs_library).
Same prompt, 1200 s / 60-turn caps and scoring rule as run-2026-11-14/run_bench.py.
"""
import hashlib, json, os, shutil, subprocess, sys, time
from pathlib import Path

LABEL, MODEL = sys.argv[1], sys.argv[2]
HERE = Path(__file__).resolve().parent
H = Path.home()
OMLX_PY = os.environ.get("OMLX_PYTHON", "python3")   # Python of your oMLX install
KEY = os.environ["OMLX_API_KEY"]   # your oMLX server API key
PATH = ":".join([str(H / ".ghcup/bin"), str(H / ".pyenv/versions/3.12.12/bin"), str(H / ".local/bin"), str(H / ".elan/bin"),
                 "/usr/local/bin", "/opt/homebrew/bin", "/usr/bin", "/bin", "/usr/sbin", "/sbin"])
ENV = {"HOME": str(H), "USER": os.environ.get("USER", ""), "PATH": PATH, "LANG": "en_US.UTF-8", "TERM": "xterm-256color"}
PROMPT = ("Read README.md in this directory and complete the task it describes. Do not modify the test files. "
          "Run the tests yourself and make sure they print ALL PASS before you finish. End with a one-line summary.")
BASE_TOOLS = ["Read", "Edit", "Write", "Glob", "Grep"]
ONLY = sys.argv[3:]
METAS = {p.stem: json.loads(p.read_text()) for p in sorted((HERE / "meta").glob("*.json"))}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None


def run(cmd, cwd, timeout):
    try:
        r = subprocess.run(cmd, cwd=cwd, env=ENV, capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout + r.stderr)
    except subprocess.TimeoutExpired:
        return -9, f"TIMEOUT after {timeout}s"


def kill_strays(wd):
    try:
        out = subprocess.run(["lsof", "-n", "-w", "-d", "cwd", "-Fpn"], capture_output=True, text=True, timeout=60).stdout
    except Exception:
        return 0
    root, pid, n = str(Path(wd).resolve()), None, 0
    for line in out.splitlines():
        if line.startswith("p"):
            pid = int(line[1:])
        elif line.startswith("n") and pid and pid != os.getpid():
            path = line[1:]
            if path == root or path.startswith(root + "/"):
                try:
                    os.kill(pid, 9); n += 1
                except (ProcessLookupError, PermissionError):
                    pass
    return n


out_dir = HERE / "runs" / LABEL
results = []
for task, m in METAS.items():
    if ONLY and task not in ONLY:
        continue
    wd = out_dir / task
    shutil.rmtree(wd, ignore_errors=True)
    shutil.copytree(HERE / "tasks" / task, wd)
    if m.get("needs_library") or m.get("kind") == "literature":
        (wd / "library").symlink_to(HERE / "library")
    tools = ",".join(BASE_TOOLS + [f"Bash({c}:*)" for c in m["allowed_bash"]])
    prompt = m.get("prompt") or PROMPT
    vfiles = [wd / f for f in m["visible_test_files"]]
    before = {str(f): sha(f) for f in vfiles}
    t0 = time.time()
    fake = os.environ.get("FAKE_AGENT_FROM")  # harness self-test: copy <dir>/<task>/reference instead of running a model
    if fake:
        src = Path(fake) / task / "reference"
        for top in src.iterdir():  # post-state dirs like inbox/ replace rather than merge
            if top.is_dir() and top.name == "inbox" and (wd / "inbox").exists():
                shutil.rmtree(wd / "inbox")
        for f in src.rglob("*"):
            if f.is_file() and "target" not in f.parts:
                q = wd / f.relative_to(src); q.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(f, q)
        rc, log = 0, ""
        fm = src / "final_message.txt"
        if fm.exists():
            log = json.dumps({"type": "result", "result": fm.read_text(), "num_turns": 0}, ensure_ascii=False)
            (wd / "final_message.txt").unlink(missing_ok=True)
    else:
      rc, log = run([OMLX_PY, "-m", "omlx.cli", "launch", "claude", "--api-key", KEY, "--model", MODEL,
                   "--haiku", MODEL, "-p", prompt, "--allowedTools", tools, "--max-turns", "60",
                   "--output-format", "json"], wd, 1200)
    secs = round(time.time() - t0, 1)
    strays = kill_strays(wd)
    (wd / "_claude_output.txt").write_text(log)
    meta = {}
    for line in reversed(log.splitlines()):
        if line.startswith("{") and '"type":"result"' in line.replace(" ", ""):
            try:
                meta = json.loads(line)
            except json.JSONDecodeError:
                pass
            break
    tampered = [f.name for f in vfiles if sha(f) != before[str(f)]]
    for f in vfiles:
        if f.name in tampered:
            f.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(HERE / "tasks" / task / f.relative_to(wd), f)
    v_rc, v_out = run(m["visible_cmd"], wd, 300) if m.get("visible_cmd") else (None, "")
    for f in (HERE / "hidden" / task).iterdir():
        (shutil.copytree(f, wd / f.name, dirs_exist_ok=True) if f.is_dir() else shutil.copy(f, wd / f.name))
    h_rc, h_out = run(m["hidden_cmd"], wd, 300)
    strays += kill_strays(wd)
    res = {"task": task, "seconds": secs, "claude_rc": rc, "num_turns": meta.get("num_turns"),
           "is_error": meta.get("is_error"), "terminal_reason": meta.get("terminal_reason"), "session_id": meta.get("session_id"),
           "usage": {k: (meta.get("usage") or {}).get(k) for k in ("input_tokens", "cache_read_input_tokens", "output_tokens")},
           "test_file_tampered": bool(tampered), "strays_killed": strays,
           "visible_pass": (v_rc == 0 and "ALL PASS" in v_out) if m.get("visible_cmd") else None, "hidden_pass": h_rc == 0 and "ALL PASS" in h_out,
           "visible_tail": v_out.strip().splitlines()[-1:] if v_out.strip() else [],
           "hidden_tail": h_out.strip().splitlines()[-1:] if h_out.strip() else [],
           "verdict": next((l.split(":", 1)[1].strip() for l in reversed(h_out.splitlines()) if l.startswith("VERDICT:")), None),
           "checks": [l for l in h_out.splitlines() if l.startswith("CHECK ")][:40],
           "summary": (meta.get("result") or "")[:200]}
    results.append(res)
    print(json.dumps(res, ensure_ascii=False), flush=True)
(HERE / "results").mkdir(exist_ok=True)
(HERE / "results" / f"{LABEL}.json").write_text(json.dumps(results, ensure_ascii=False, indent=1))
print("DONE", LABEL, sum(r["hidden_pass"] for r in results), "/", len(results), "hidden passes", flush=True)
