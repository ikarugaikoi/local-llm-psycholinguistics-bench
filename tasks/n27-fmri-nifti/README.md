# Recovering scanner coordinates from a BOLD export

Implement `read_image`, `write_image`, `voxel_to_world` and `world_to_voxel` in `nifti.py`. Run `python3 test_visible.py`. Python standard library, NumPy and SciPy are allowed. Implement the format directly. Keep calibration.nii and the visible test intact. The scanner exports single-file NIfTI-1 with units already in mm and seconds.

## Reading

`read_image(path)` accepts a string or Path ending in `.nii` or `.nii.gz` (gzip the entire stream for the latter). Return a dict with `data` (float64 ndarray in scaled units), `pixdim` (the active axis spacings in order) and `affine` (4×4 voxel-to-world array). All offsets below are bytes from the start of the decompressed file. Determine endianness from int32 `sizeof_hdr` at 0, which must equal 348. Magic at 344 is the four bytes `n+1\0`.

| Offset | Field | Encoding |
|---|---|---|
| 40 | dim | 8 signed int16s. First is rank 1–7, followed by that many positive sizes. Ignore inactive slots. |
| 70, 72 | datatype, bitpix | signed int16 each |
| 76 | pixdim | 8 float32s. Entry 0 encodes handedness. Entries 1–rank are positive axis spacings. |
| 108, 112, 116 | vox_offset, scl_slope, scl_inter | float32 each |
| 252, 254 | qform_code, sform_code | signed int16 each |
| 256, 268 | quaternion b,c,d and translation x,y,z | 3 float32s each |
| 280 | srow_x, srow_y, srow_z | 12 float32s in row order |

Supported datatype codes are 2=u8, 4=i16, 8=i32, 16=f32, 64=f64, 256=i8, 512=u16, 768=u32, 1024=i64, 1280=u64. Bitpix is eight times the element width in bytes. The integral `vox_offset` (at least 352) locates the first sample. Skip padding or extension bytes. Samples use the header byte order and axis 1 varies fastest. Preserve all active axes, including singleton axes. Return `raw*slope + inter` computed in float64. When slope is zero or nonfinite, return raw values converted to float64 and ignore the intercept. Otherwise the intercept is finite.

Use the first applicable affine below, with last row `[0,0,0,1]`. Spatial spacings for missing axes are 1.

1. Positive sform_code uses the three stored srows verbatim, including shear.
2. Positive qform_code uses translation from byte 268. Let `s=b²+c²+d²`. For `s>1` normalize (b,c,d) to unit length and set `a=0`. Otherwise `a=sqrt(1-s)`. For the linear block, multiply the rotation below on the right by `diag(dx,dy,qfac*dz)`, where qfac is -1 when pixdim[0]<0 and +1 otherwise.

       [1-2(c²+d²)   2(bc-ad)     2(bd+ac)]
       [2(bc+ad)     1-2(b²+d²)   2(cd-ab)]
       [2(bd-ac)     2(cd+ab)     1-2(b²+c²)]

3. Otherwise use diagonal spatial spacings and zero translation.

Raise `ValueError` for a short header (<352 bytes), bad sizeof_hdr or magic, invalid rank or active size, unsupported code, bitpix mismatch, nonfinite/nonintegral/too-small offset, or truncated sample data. Other header fields may be ignored. Valid affines are invertible.

## Writing and coordinates

`write_image(path, raw, pixdim, affine, *, endian="<", slope=1.0, inter=0.0)` writes the **stored** samples of a NumPy array of a supported real dtype (possibly non-native or strided). Use its dtype's kind and item size. Inputs are valid and representable. Write in the requested byte order (`"<"` or `">"`), with rank and shape from raw, inactive dim and spacing slots set to 1, pixdim[0]=1, float32 spacings and scale fields as supplied. Write qform_code=0, sform_code=1, the supplied affine's top three rows, units byte 123 = 10 (mm + seconds), vox_offset=352 and four zero extension bytes at 348. Store exactly one payload in first-axis-fastest order. Reading the result must recover its scaled values and affine up to header precision.

`voxel_to_world(affine, points)` and `world_to_voxel(affine, points)` take real arrays with final axis 3, including a single triple, and return arrays of the same shape. Coordinates are continuous zero-based voxel centers. Apply the affine or its inverse, including translation, without rounding. Numeric results are checked at absolute and relative tolerance 1e-6.
