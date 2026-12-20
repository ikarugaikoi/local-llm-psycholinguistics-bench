"""Build blind copies of all delegation runs for audit 2 and re-judging.
blind/<task>/<ID>/work = final workspace (grading files removed, labels scrubbed, fake _claude_output.txt);
blind/<task>/<ID>/final_message.txt, checks.txt (current checker). Map: blind_map.json (keep away from auditors)."""
import json, os, random, re, shutil, sys, tempfile
from pathlib import Path
sys.argv = [sys.argv[0], "none"]
import judge as J
HERE = J.HERE; OUT2 = J.OUT2; N = OUT2.parent
BL = N / "blind"; SNAP = N / "_audit1_snapshot"
LABELS = ["fn", "fnq8", "qwen4q4k", "qwen4q8", "qwen4c"]
rng = random.Random(20261213)
mp = {}
if BL.exists(): shutil.rmtree(BL)
for task in sorted(p.name for p in OUT2.iterdir() if p.name.startswith("d")):
    meta = json.loads((OUT2 / task / "meta.json").read_text())
    hid = {p.name for p in (OUT2 / task / "hidden").iterdir()} | {p.name for p in (SNAP / task / "hidden").iterdir()}
    orig = {p.name for p in (OUT2 / task / "task").iterdir()}
    runs = [(l, r) for l in LABELS for r in (1, 2, 3)]
    ids = rng.sample(range(100, 1000), len(runs))
    for (l, r), i in zip(runs, ids):
        lab = f"{l}-r{r}"; bid = f"R{i}"; mp[f"{task}/{bid}"] = lab
        src = HERE / "runs" / lab / task; dst = BL / task / bid; w = dst / "work"
        shutil.copytree(src, w, symlinks=True, ignore=shutil.ignore_patterns("node_modules", "target", "__pycache__", ".claude", "_claude_output.txt"))
        for n in list(os.listdir(w)):
            if (n in hid and n not in orig) or n.startswith("_grading"):
                p = w / n; shutil.rmtree(p) if p.is_dir() and not p.is_symlink() else p.unlink()
            elif n in hid and n in orig:   # grading overwrote a task file of the same name: restore the original
                p = w / n; shutil.rmtree(p) if p.is_dir() and not p.is_symlink() else p.unlink()
                s = OUT2 / task / "task" / n; shutil.copytree(s, p, symlinks=True) if s.is_dir() else shutil.copy2(s, p)
        msg = J.final_message(src)
        pat = re.compile(re.escape(lab) + r"(?![0-9])")
        for f in w.rglob("*"):
            if f.is_file() and not f.is_symlink() and f.stat().st_size < 5_000_000:
                try: t = f.read_text()
                except Exception: continue
                if pat.search(t): f.write_text(pat.sub(bid, t))
        msg = pat.sub(bid, msg)
        (dst / "final_message.txt").write_text(msg)
        (w / "_claude_output.txt").write_text(json.dumps({"type": "result", "result": msg}, ensure_ascii=False) + "\n")
        with tempfile.TemporaryDirectory() as td:
            t2 = Path(td) / task; shutil.copytree(w, t2, symlinks=True)
            for p in (OUT2 / task / "hidden").iterdir():
                (shutil.copytree(p, t2 / p.name, dirs_exist_ok=True) if p.is_dir() else shutil.copy2(p, t2 / p.name))
            checks, v = J.run_checker(t2, meta)
        (dst / "checks.txt").write_text("\n".join(checks + [f"VERDICT: {v}"]) + "\n")
    print(task, "done", flush=True)
(HERE / "blind_map.json").write_text(json.dumps(mp, indent=1))
