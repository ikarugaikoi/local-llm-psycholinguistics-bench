import csv
import math
import unittest
from pathlib import Path

import numpy as np
from glm import analyze


class DemoOLS(unittest.TestCase):
    def test_word_onsets_and_ols(self):
        root = Path("demo")
        func = root / "derivatives/fmriprep/sub-01/func"
        prefix = "sub-01_task-reading_run-01"
        out = analyze(root, {"word slope": {"word:pm": 1}})
        names = ["word", "word:pm", "trans_x", "trans_y", "trans_z", "rot_x", "rot_y", "rot_z", "intercept"]
        self.assertEqual(out["names"], names)
        t = np.arange(33.)
        h = np.exp(-t)*(t**5/math.factorial(5) - t**15/(6*math.factorial(15)))
        h /= h.sum()
        # StartTime is 1 s. Only the first event contributes at 1, 3, ..., 11 s.
        np.testing.assert_allclose(out["design"][:6,:2], np.outer(h[1:12:2], [1., -1.]))
        x = np.asarray(out["design"])
        with (func / (prefix + "_desc-confounds_timeseries.tsv")).open() as stream:
            motion = [[float(row[k]) for k in names[2:-1]] for row in csv.DictReader(stream, delimiter="\t")]
        np.testing.assert_allclose(x[:,2:-1], motion)
        np.testing.assert_array_equal(x[:,-1], np.ones(30))
        y = np.load(func / (prefix + "_space-MNI152NLin2009cAsym_desc-preproc_bold.npy"))
        beta = np.linalg.lstsq(x, y, rcond=None)[0]
        np.testing.assert_allclose(out["beta"], beta, rtol=2e-7, atol=2e-8)
        np.testing.assert_allclose(out["effects"], beta[1:2], rtol=2e-7, atol=2e-8)
        np.testing.assert_array_equal(out["rho"], np.zeros(2))


if __name__ == "__main__":
    if not unittest.main(exit=False).result.wasSuccessful():
        raise SystemExit(1)
    print("ALL PASS")
