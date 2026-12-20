import csv
import hashlib
import json
import math
import tempfile
import unittest
from pathlib import Path

import numpy as np
from scipy.linalg import solve_triangular
from scipy.stats import gamma
from glm import analyze


MOTION = "trans_x trans_y trans_z rot_x rot_y rot_z".split()
RUNS = [
    # seed, N, TR, M, reference bin, cutoff, conditions, voxels
    (2801, 64, 2., 1, 0, 512., ["kana"], 1),
    (2802, 83, 1.5, 6, 5, 48., ["verb", "noun"], 4),
    (2803, 96, 1.25, 4, 1, 60., ["stem", "Word", "suffix"], 3),
    (2804, 78, 2.1, 5, 3, 100., ["late", "early"], 2),
    (2805, 125, 1., 4, 0, 300., ["probe"], 4),
]


def tsv(path, header, rows):
    with path.open("w", newline="") as stream:
        w = csv.writer(stream, delimiter="\t")
        w.writerow(header)
        w.writerows(rows)


def export_confounds(path, order, cols):
    rows = zip(*(cols[k] for k in order))
    tsv(path, order, (["n/a" if np.isnan(val) else val for val in row] for row in rows))
    path.with_suffix(".json").write_text(json.dumps({"framewise_displacement": {"Units": "mm"}}))


def oracle_design(events, motion, tr, m, r, cutoff):
    n = len(motion)
    dt = tr / m
    bins = range(n*m)
    names, cols = [], []
    # Weights linking each acquisition to each earlier microtime bin.
    times = dt*np.arange(int(32/dt)+1)
    kernel = gamma.pdf(times, 6) - gamma.pdf(times, 16)/6
    kernel /= kernel.sum()
    lag = (m*np.arange(n)+r)[:, None] - np.arange(n*m)
    conv = np.where((lag >= 0) & (lag < len(kernel)), kernel[lag.clip(0, len(kernel)-1)], 0.)
    for name in sorted({e[0] for e in events}):
        group = [e for e in events if e[0] == name]
        # Each column models one event; combine after sampling the response.
        event_bins = np.zeros((n*m, len(group)))
        for j, (_, on, dur, _) in enumerate(group):
            for i in bins:
                if dur:
                    seconds = min((i+1)*dt, on+dur) - max(i*dt, on)
                    event_bins[i,j] = max(0., seconds)/dt
                else:
                    event_bins[i,j] = i == math.floor(on/dt)
        sampled = conv @ event_bins
        values = np.array([e[3] for e in group])
        cols.extend([sampled.sum(axis=1), sampled @ (values-values.mean())])
        names.extend([name, name+":pm"])
    for k in range(1, min(n-1, int(2*n*tr/cutoff))+1):
        names.append("dct"+str(k))
        cols.append([math.sqrt(2/n)*math.cos(math.pi*(i+.5)*k/n) for i in range(n)])
    return names+MOTION+["intercept"], np.column_stack([*cols, motion, np.ones(n)])


def paths(root, seed):
    sub = f"sub-{seed % 100 + 10}"
    stem = f"{sub}_task-{['localizer', 'reading'][seed % 2]}_run-{seed % 11 + 1:03d}"
    func = Path(sub, "func")
    deriv = root / "derivatives/fmriprep" / func
    deriv.mkdir(parents=True, exist_ok=True)
    (root / func).mkdir(parents=True, exist_ok=True)
    return (root / func / (stem + "_events.tsv"),
            deriv / (stem + "_desc-confounds_timeseries.tsv"),
            deriv / (stem + "_space-MNI152NLin2009cAsym_desc-preproc_bold.npy"))


def make_run(root, spec):
    seed, n, tr, m, r, cutoff, types, v = spec
    rng = np.random.default_rng(seed)
    events = []
    for i, label in enumerate(types):
        for j in range(13):
            on = [-tr*.6, n*tr+tr, n*tr-tr/4, 5*tr, 5*tr][j] if j < 5 else rng.uniform(0, n*tr*.94)
            dur = tr*(1.3125+i*.2) if j % 3 != 1 else 0.
            events.append((label, on, dur, float(rng.integers(0, 8))+i*9.))
        events.append((label, -.25*tr, 0., -11.))
    rng.shuffle(events)
    original = rng.normal(size=(n,6)) * [.1, .1, .1, .002, .002, .002]
    names, x = oracle_design(events, original, tr, m, r, cutoff)
    events_path, confounds, bold = paths(root, seed)
    (root/"model.json").write_text(json.dumps(dict(MicrotimeResolution=m, HighPassSeconds=cutoff)))
    side = {"RepetitionTime": tr}
    if r:
        side.update(SliceTimingCorrected=True, StartTime=round(r*tr/m, 8))
    elif seed == 2805:
        side["SliceTimingCorrected"] = False
    bold.with_suffix(".json").write_text(json.dumps(side))
    tsv(events_path, ["onset","duration","surprisal","note","trial_type"],
        [(on, dur, val, "trial", label) for label, on, dur, val in events])
    y = x @ rng.normal(size=(len(names),v))
    innovations = rng.normal(size=y.shape)
    for i in range(1, n):
        innovations[i] += np.resize([.64, -.73, .21, .83], v)*innovations[i-1]
    if seed == 2805:
        innovations[:,0] = (-1.)**np.arange(n)
        innovations[:,1] = np.sin(np.arange(n)*.11)
    y += innovations
    np.save(bold, y)
    delta = np.diff(original, axis=0, prepend=np.nan)
    dy = np.diff(y, axis=0, prepend=np.nan)
    cols = {
        "framewise_displacement": np.abs(delta) @ [1, 1, 1, 50, 50, 50],
        "dvars": np.sqrt(np.mean(dy**2, axis=1)),
        "std_dvars": np.sqrt(np.mean(dy**2, axis=1) / (2*y.var(axis=0, ddof=1).mean())),
        "csf": rng.normal(600, 2, n),
        "cosine_00": np.sqrt(2/n) * np.cos((np.arange(n)+.5)*np.pi/n),
    }
    for k, name in enumerate(MOTION):
        cols[name] = original[:, k]
        cols[name + "_power2"] = original[:, k]**2
        cols[name + "_derivative1"] = delta[:, k]
        cols[name + "_derivative1_power2"] = delta[:, k]**2
    order = rng.permutation(list(cols))
    export_confounds(confounds, order, cols)
    # Orphan tables from the same task, with a different run entity.
    for table in (events_path, confounds):
        prefix, suffix = table.name.split("_run-")
        run, kind = suffix.split("_", 1)
        other = "002" if run == "001" else "001"
        orphan = table.with_name(f"{prefix}_run-{other}_{kind}")
        if table == events_path:
            tsv(orphan, ["onset", "duration", "trial_type", "surprisal"], [[1, 0, "rest", 2]])
        else:
            # Reverse the signs of all six motion traces and their first differences.
            # FD and squared terms then remain consistent with the alternate motion.
            signed = set(MOTION + [name + "_derivative1" for name in MOTION])
            alternate = {k: -series if k in signed else series for k, series in cols.items()}
            export_confounds(orphan, order, alternate)
    contrasts = {"z-last": {types[0]+":pm": -.75, "rot_z": .2, "intercept": 1.}}
    if v > 1:
        contrasts["a-first"] = {types[-1]: 1., "trans_y": -.3}
        if "dct1" in names:
            contrasts["drift"] = {"dct1": 1., types[0]: -.4}
    return names, x, y, contrasts


def qr_fit(x, y):
    q, r = np.linalg.qr(x, mode="reduced")
    return solve_triangular(r, q.T@y), r


def expected_fit(names, x, y, contrasts, ar):
    n,p = x.shape
    v = y.shape[1]
    c = np.array([[row.get(k, 0) for k in names] for row in contrasts.values()])
    result = {k: [] for k in ["rho","beta","t","effects","contrast_t"]}
    for series in y.T:
        preliminary, _ = qr_fit(x, series)
        resid = series-x@preliminary
        a = np.clip(resid[1:]@resid[:-1]/(resid[:-1]@resid[:-1]), -.8, .8) if ar else 0.
        w = np.eye(n) - a*np.eye(n, k=-1)
        w[0,0] = math.sqrt(1.-a*a)
        z = w@x
        b, r = qr_fit(z, w@series)
        sigma = np.linalg.norm(w@(series-x@b))/math.sqrt(n-p)
        # Standard errors from triangular solves, independently of covariance inversion.
        vectors = np.vstack([np.eye(p), c])
        se = sigma*np.linalg.norm(solve_triangular(r.T, vectors.T, lower=True), axis=0)
        result["rho"].append(a)
        result["beta"].append(b)
        result["t"].append(b/se[:p])
        result["effects"].append(c@b)
        result["contrast_t"].append((c@b)/se[p:])
    return {k: np.array(val).T for k,val in result.items()}


class RunTests(unittest.TestCase):
    def check_array(self, actual, expected):
        self.assertEqual(np.shape(actual), np.shape(expected))
        np.testing.assert_allclose(actual, expected, rtol=2e-7, atol=2e-8)

    def test_demo_integrity(self):
        hashes = {
            "derivatives/fmriprep/sub-01/func/sub-01_task-reading_run-01_desc-confounds_timeseries.json":
                "2d504e7c39ae09c14ed083a9dd81dc4d5cdeaaecd4fb6b6c57b34130c8c57bc3",
            "derivatives/fmriprep/sub-01/func/sub-01_task-reading_run-01_desc-confounds_timeseries.tsv":
                "cedcb11cadff96681b1b5ea02a9ed3538fffe6945cfe829cfd055ed31f8a5a22",
            "derivatives/fmriprep/sub-01/func/sub-01_task-reading_run-01_space-MNI152NLin2009cAsym_desc-preproc_bold.json":
                "cfd1075d64a2e100cbe4bd4472caf062a5553c515a64a18f35d71a6d60559702",
            "derivatives/fmriprep/sub-01/func/sub-01_task-reading_run-01_space-MNI152NLin2009cAsym_desc-preproc_bold.npy":
                "358351386927270d32ca1c6de85e3cf2c794832084dffdd52099ac9344b5f096",
            "model.json":
                "ce072d5306f5b91894956225e8916e35e25ee27dc7ae60e8694556810d6ad15f",
            "sub-01/func/sub-01_task-reading_run-01_events.tsv":
                "4921294404815d9df320d29a51b15f7429a25dcc7f7fde7e1a3b734c869f2cb7",
        }
        for name, digest in hashes.items():
            f = Path("demo", name)
            self.assertTrue(f.is_file(), name)
            self.assertEqual(hashlib.sha256(f.read_bytes()).hexdigest(), digest)

    def check_runs(self, mode, keys):
        for spec in RUNS:
            with self.subTest(seed=spec[0]), tempfile.TemporaryDirectory(dir=".") as tmp:
                names, x, y, contrasts = make_run(Path(tmp), spec)
                out = analyze(tmp, contrasts, mode)
                self.assertEqual(out["names"], names)
                expected = expected_fit(names, x, y, contrasts, mode == "ar1")
                if mode == "ar1" and spec[0] == 2805:
                    self.assertEqual(set(expected["rho"][:2]), {-.8,.8})
                expected["design"] = x
                for key in keys:
                    with self.subTest(key=key):
                        self.check_array(out[key], expected[key])

    def test_empty_contrasts(self):
        with tempfile.TemporaryDirectory(dir=".") as tmp:
            make_run(Path(tmp), RUNS[0])
            out = analyze(Path(tmp), {})
            for key in ["effects", "contrast_t"]:
                self.assertEqual(np.shape(out[key]), (0, 1))

    def test_missing_raw_motion(self):
        with tempfile.TemporaryDirectory(dir=".") as tmp:
            root = Path(tmp)
            make_run(root, RUNS[0])
            _, confounds, _ = paths(root, RUNS[0][0])
            with confounds.open() as stream:
                header, *rows = csv.reader(stream, delimiter="\t")
            for axis, key in enumerate(MOTION):
                with self.subTest(key=key):
                    i = 0 if axis % 2 == 0 else -1
                    j = header.index(key)
                    saved = rows[i][j]
                    rows[i][j] = "n/a"
                    tsv(confounds, header, rows)
                    with self.assertRaises(ValueError):
                        analyze(root, {})
                    rows[i][j] = saved

    def test_slice_time_reference(self):
        # Keep the same acquisition and onset-zero impulse. Only its sampling time changes.
        with tempfile.TemporaryDirectory(dir=".") as tmp:
            root = Path(tmp)
            make_run(root, RUNS[0])
            events, _, bold = paths(root, RUNS[0][0])
            tsv(events, ["onset", "duration", "trial_type", "surprisal"],
                [[0, 0, "probe", 1], [24, 0, "probe", 3]])
            (root/"model.json").write_text(json.dumps({"MicrotimeResolution": 4, "HighPassSeconds": 512}))
            times = np.arange(0, 32.5, .5)
            kernel = gamma.pdf(times, 6) - gamma.pdf(times, 16)/6
            kernel /= kernel.sum()
            for corrected, offset, r in [(True, 1.5, 3), (True, 0, 0), (False, None, 0), (None, None, 0)]:
                with self.subTest(corrected=corrected, offset=offset):
                    side = {"RepetitionTime": 2}
                    if corrected is not None:
                        side["SliceTimingCorrected"] = corrected
                    if offset is not None:
                        side["StartTime"] = offset
                    bold.with_suffix(".json").write_text(json.dumps(side))
                    out = analyze(root, {})
                    self.check_array(np.asarray(out["design"])[:10, 0], kernel[r:40:4])

    def test_microtime_design(self):
        self.check_runs("ols", ["design"])

    def test_ols_statistics(self):
        self.check_runs("ols", ["beta","t","effects","contrast_t","rho"])

    def test_voxelwise_whitening(self):
        self.check_runs("ar1", ["rho","beta","t","effects","contrast_t","design"])


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromModule(__import__(__name__))
    result = unittest.TestResult()
    suite.run(result)
    grouped = {}
    for case, trace in result.failures + result.errors:
        parent = getattr(case, "test_case", case)
        grouped.setdefault(parent.id().split(".")[-1], []).append(case.id())
    for key, cases in grouped.items():
        print(f"FAIL {key} ({len(cases)} failures, first {cases[0]})")
    if not result.wasSuccessful():
        raise SystemExit(1)
    print(f"{result.testsRun} check groups")
    print("ALL PASS")
