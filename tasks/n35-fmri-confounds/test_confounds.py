"""Visible examples. Run python3 test_confounds.py in the task directory."""

import math
from pathlib import Path

import numpy as np

from confounds import select_confounds

STEM = Path("derivatives/fmriprep/sub-01/func/sub-01_task-reading_run-01_desc-confounds_timeseries")
TSV, JSON = STEM.with_suffix(".tsv"), STEM.with_suffix(".json")
MOTION = "trans_x trans_y trans_z rot_x rot_y rot_z".split()
CSF = [12, 12.25, 12.5, 12, 11.5, 11, 10.75, 11]


def check(policy, names, rows, columns):
    result = select_confounds(TSV, JSON, policy)
    assert isinstance(result, tuple) and len(result) == 3, "expected a triple"
    matrix, actual_names, mask = result
    assert isinstance(actual_names, list) and actual_names == names, f"column order {actual_names}"
    assert isinstance(mask, np.ndarray) and mask.dtype.kind in "iu", "expected integer sample indices"
    np.testing.assert_array_equal(mask, rows)
    assert isinstance(matrix, np.ndarray) and matrix.dtype.kind == "f" and matrix.itemsize == 8
    np.testing.assert_allclose(matrix, np.column_stack(columns)[rows], rtol=0, atol=1e-10)


def motion_and_tissue():
    columns = [
        [round((i+j)/(16 if j < 3 else 1024), 6) for i in range(8)]
        for j in range(6)
    ]
    columns.extend([CSF, [0, 0.25, 0.25, -0.5, -0.5, -0.5, -0.25, 0.25]])
    check({"motion": 6, "signals": {"csf": "derivative"}},
          MOTION + ["csf", "csf_derivative1"], list(range(8)), columns)


def combined_with_cosine():
    component = [0.25, -0.25, 0.5, 0, -0.5, 0.125, 0, -0.125]
    cosine = [round(0.5 * math.cos(math.pi * (i + 0.5) / 8), 6) for i in range(8)]
    check({"acompcor": {"masks": ["combined"], "count": 1}, "cosine": True},
          ["a_comp_cor_00", "cosine_00"], list(range(8)), [component, cosine])


def drop_on_fd():
    check({"scrub": {"fd": 0.5}, "non_steady_state": True, "signals": {"csf": "basic"}},
          ["csf"], [1, 2, 4, 5, 6], [CSF])


def unavailable_component():
    try:
        select_confounds(TSV, JSON, {"acompcor": {"masks": ["combined"], "count": 3}})
    except ValueError:
        return
    raise AssertionError("expected ValueError for three requested, two available")


if __name__ == "__main__":
    failures = 0
    for case in (motion_and_tissue, combined_with_cosine, drop_on_fd, unavailable_component):
        try:
            case()
        except Exception as exc:
            print(f"FAIL {case.__name__}: {type(exc).__name__} {exc}")
            failures += 1
    if failures:
        raise SystemExit(1)
    print("4 visible cases: ALL PASS")
