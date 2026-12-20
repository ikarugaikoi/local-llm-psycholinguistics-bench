import tempfile
import unittest
from pathlib import Path

import numpy as np
import nifti


class ScannerExample(unittest.TestCase):
    def test_calibration_scan(self):
        img = nifti.read_image(Path(__file__).with_name("calibration.nii"))
        np.testing.assert_equal(img["data"], np.array([[[3.], [5.]], [[4.], [6.]]]))
        np.testing.assert_equal(img["pixdim"], [2., 3., 4.])
        affine = np.diag([2., 3., 4., 1.])
        np.testing.assert_allclose(img["affine"], affine)
        np.testing.assert_allclose(nifti.voxel_to_world(affine, [1., .5, 2.]), [2., 1.5, 8.])

    def test_write_and_read(self):
        raw = np.arange(12, dtype="int16").reshape(3, 2, 2)
        affine = np.eye(4)
        with tempfile.TemporaryDirectory(dir=".") as tmp:
            path = Path(tmp) / "echo.nii.gz"
            nifti.write_image(path, raw, [1, 1, 1], affine, slope=2., inter=-1.)
            np.testing.assert_equal(nifti.read_image(path)["data"], 2*raw-1)


if __name__ == "__main__":
    if not unittest.main(exit=False).result.wasSuccessful():
        raise SystemExit(1)
    print("ALL PASS")
