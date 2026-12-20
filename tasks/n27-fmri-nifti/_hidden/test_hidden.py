"""Build scanner streams with struct and decode written payloads independently."""
import gzip
import hashlib
import itertools
import math
import struct
import tempfile
import unittest
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation
import nifti


# struct format and byte width for each wire code.
FORMATS = {2: "B", 4: "h", 8: "i", 16: "f", 64: "d",
           256: "b", 512: "H", 768: "I", 1024: "q", 1280: "Q"}
SPACING = (1.25, 2.5, 3.75, .75, 2., 1., 4.)
SROWS = np.array([[0, -2, .5, 22], [3, .25, 0, -7], [.25, 0, 4, 11], [0, 0, 0, 1.]])
SHIFT = (-13., 7., 29.)


def scanner(shape=(2, 3, 2), code=4, endian="<", slope=1., inter=0.,
            qcode=0, scode=0, quat=(0., 0., 0.), qfac=1., offset=400):
    buf = bytearray(offset)
    def field(at, fmt, *v):
        struct.pack_into(endian + fmt, buf, at, *v)
    rank = len(shape)
    fmt = FORMATS[code]
    field(0, "i", 348)
    field(40, "8h", rank, *shape, *([-12] * (7-rank)))
    field(70, "2h", code, 8 * struct.calcsize("=" + fmt))
    field(76, "8f", qfac, *SPACING[:rank], *([91.] * (7-rank)))
    field(108, "3f", offset, slope, inter)
    buf[123] = 10
    if offset > 352:
        buf[348] = 1
        field(352, "2i", offset - 352, 6)  # NIfTI comment extension
        buf[360:371] = b"reader test"
    field(252, "2h", qcode, scode)
    field(256, "6f", *quat, *SHIFT)
    field(280, "12f", *SROWS[:3].ravel())
    buf[344:348] = b"n+1\0"
    # Generate values by index and pack each, traversing last axis outermost.
    grid = np.empty(shape)
    for rev in itertools.product(*(range(n) for n in reversed(shape))):
        ix = rev[::-1]
        v = sum((j+2)*x for j, x in enumerate(ix))
        if fmt in "hbiqfd":
            v -= 19
        if fmt in "fd":
            v += .375
        if fmt in "Qq":
            v += 2**40
        grid[ix] = v
        buf.extend(struct.pack(endian + fmt, v))
    return buf, grid


class WireTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=".")
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)

    def load(self, wire, compressed):
        path = self.base / ("scan.nii.gz" if compressed else "scan.nii")
        path.write_bytes(gzip.compress(wire, mtime=0) if compressed else wire)
        return nifti.read_image(path)

    def test_calibration_fixture(self):
        file = Path("calibration.nii")
        self.assertTrue(file.is_file(), "missing calibration.nii")
        self.assertEqual(hashlib.sha256(file.read_bytes()).hexdigest(),
                         "6dcaf75a9511465e81f8715978d52a7773b270adaabb503b9dce047b3d43065e")

    def test_wire_types_axes_and_scaling(self):
        rng = np.random.default_rng(2719)
        scales = [(0., 91.), (float("nan"), -8.), (-2.5, 3.), (float("inf"), 5.), (.25, -1.)]
        for i, code in enumerate(FORMATS):
            for j, (order, compressed) in enumerate(itertools.product("<>", (False, True))):
                rank = 1 + (i+j) % 7
                shape = tuple(rng.integers(1, 4, rank))
                slope, inter = scales[(2*i+j) % len(scales)]
                with self.subTest(code=code, order=order, rank=rank, slope=slope):
                    buf, raw = scanner(shape, code, order, slope, inter)
                    img = self.load(buf, compressed)
                    expected = raw*slope+inter if slope and np.isfinite(slope) else raw
                    self.assertIsInstance(img["data"], np.ndarray)
                    self.assertEqual((img["data"].dtype.kind, img["data"].itemsize), ("f", 8))
                    np.testing.assert_array_equal(img["data"], expected)
                    np.testing.assert_allclose(img["pixdim"], SPACING[:rank], atol=1e-6, rtol=1e-6)
                    diag = list(SPACING[:min(rank, 3)]) + [1.] * max(0, 3-rank) + [1.]
                    np.testing.assert_allclose(img["affine"], np.diag(diag), atol=1e-6, rtol=1e-6)

    def test_qform_handedness_and_precedence(self):
        for quat, qfac, scode in itertools.product(
                [(0., .25, -.5), (.61, -.72, .71), (0., 0., 1.)], [-1., 0., 1.], [0, 3]):
            with self.subTest(quat=quat, qfac=qfac, scode=scode):
                wire, _ = scanner(endian=">", quat=quat, qfac=qfac, qcode=2, scode=scode)
                affine = self.load(wire, True)["affine"]
                v = np.array(quat, dtype=np.float32).astype(float)
                a = math.sqrt(max(0., 1.-v@v))
                rot = Rotation.from_quat([*v, a]).as_matrix()
                expected = np.eye(4)
                expected[:3, :3] = rot @ np.diag([1.25, 2.5, -3.75 if qfac < 0 else 3.75])
                expected[:3, 3] = SHIFT
                np.testing.assert_allclose(affine, SROWS if scode else expected, atol=1e-6, rtol=1e-6)

    def test_writer_wire_layout(self):
        for i, (code, fmt) in enumerate(FORMATS.items()):
            for j, order in enumerate("<>"):
                compressed = (i+j) % 2
                path = self.base / ("copy.nii.gz" if compressed else "copy.nii")
                shape = (2, 3, 2, 1, 2) if i % 2 else (3,)
                dtype = np.dtype(fmt).newbyteorder(">" if order == "<" else "<")
                raw = np.arange(math.prod(shape)).reshape(shape).astype(dtype)[::-1]
                if fmt in "qQ":
                    raw += 2**40
                elif fmt in "fd":
                    raw -= .375
                if i % 3 == 0 and j:
                    slope, inter = float("nan"), 7.
                else:
                    slope, inter = (-.5, 3.) if i % 2 else (0., -11.)
                n = len(shape)
                with self.subTest(code=code, order=order):
                    nifti.write_image(path, raw, SPACING[:n], SROWS, endian=order, slope=slope, inter=inter)
                    buf = path.read_bytes()
                    if compressed:
                        buf = gzip.decompress(buf)
                    def field(at, fmt):
                        return struct.unpack_from(order + fmt, buf, at)
                    self.assertEqual(field(0, "i"), (348,))
                    self.assertEqual(field(40, "8h"), (n, *shape, *([1]*(7-n))))
                    self.assertEqual(field(70, "2h"), (code, 8*raw.itemsize))
                    self.assertEqual(field(76, "8f"), (1., *SPACING[:n], *([1.]*(7-n))))
                    np.testing.assert_equal(field(108, "3f"), (352., slope, inter))
                    self.assertEqual(buf[123], 10)
                    self.assertEqual(field(252, "2h"), (0, 1))
                    self.assertEqual(field(280, "12f"), tuple(SROWS[:3].ravel()))
                    self.assertEqual(buf[344:352], b"n+1\0" + bytes(4))
                    self.assertEqual(struct.unpack(order + fmt*raw.size, buf[352:]), tuple(raw.T.flat))
                    result = nifti.read_image(path)
                    np.testing.assert_array_equal(result["data"], raw*slope+inter if np.isfinite(slope) and slope else raw)
                    np.testing.assert_allclose(result["affine"], SROWS, rtol=1e-6, atol=1e-6)

    def test_coordinate_batches(self):
        rng = np.random.default_rng(2773)
        for shape in [(3,), (7, 3), (2, 4, 3)]:
            points = rng.normal(size=shape)
            expected = np.array([(SROWS @ [*p, 1.])[:3] for p in points.reshape(-1, 3)]).reshape(shape)
            for func, src, want in [(nifti.voxel_to_world, points, expected),
                                    (nifti.world_to_voxel, expected, points)]:
                got = func(SROWS, src)
                self.assertEqual(np.shape(got), shape)
                np.testing.assert_allclose(got, want, rtol=1e-6, atol=1e-6)

    def test_invalid_headers(self):
        original, _ = scanner()
        for at, fmt, value in [(0,"i",349), (40,"h",0), (40,"h",8), (42,"h",0), (44,"h",-2),
                               (70,"h",32), (72,"h",8), (108,"f",351), (108,"f",352.5),
                               (108,"f",float("nan")), (108,"f",float("inf")), (344,"4s",b"ni1\0")]:
            bad = bytearray(original)
            struct.pack_into("<"+fmt, bad, at, value)
            with self.subTest(at=at, value=value), self.assertRaises(ValueError):
                self.load(bad, False)
        for cut in (34, 351, len(original)-1):
            with self.subTest(cut=cut), self.assertRaises(ValueError):
                self.load(original[:cut], True)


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
