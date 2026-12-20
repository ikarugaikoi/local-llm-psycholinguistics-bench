# First-level model for a reading run

Implement `analyze(run_dir, contrasts, noise="ols")` in `glm.py`. Run `python3 test_visible.py`. Use Python's standard library, NumPy and SciPy. All runs are synthetic.

## Inputs and timing

`run_dir` (a string or Path) is a BIDS dataset root. For example, `demo/` contains the following files. Each dataset has exactly one BOLD array, at the path shown for its own subject, task and run labels. Other acquisitions can have events or confounds tables, so match their stems to the BOLD stem, including any leading zeros in the run number.

    model.json
    sub-01/func/
        sub-01_task-reading_run-01_events.tsv
    derivatives/fmriprep/sub-01/func/
        sub-01_task-reading_run-01_space-MNI152NLin2009cAsym_desc-preproc_bold.npy
        sub-01_task-reading_run-01_space-MNI152NLin2009cAsym_desc-preproc_bold.json
        sub-01_task-reading_run-01_desc-confounds_timeseries.tsv
        sub-01_task-reading_run-01_desc-confounds_timeseries.json

`sub`, `task` and `run` identify the participant, paradigm and acquisition. On the BOLD files, `space-MNI152NLin2009cAsym` identifies the template space and `desc-preproc` marks preprocessed data. The confounds describe the acquisition across spaces, so their filenames omit the space entity.

- The BOLD array is a finite numeric matrix of shape (N volumes, V voxels). This benchmark distributes the preprocessed voxel series in NumPy format. Its same-stem JSON sidecar supplies `RepetitionTime` (TR in seconds).
- The lab's `model.json` supplies `MicrotimeResolution` (positive integer M) and `HighPassSeconds` (positive cutoff H). With dt=TR/M, the sample for volume i is at i TR + r dt. When the BOLD sidecar has `SliceTimingCorrected: true`, `StartTime` is the slice-time reference in seconds from volume onset. It is an integer multiple of dt in [0, TR) up to floating-point roundoff. Use r=round(StartTime/dt). When correction is false or the flag is absent, use r=0.
- The raw events table has `onset` (seconds from the start of the first volume), nonnegative `duration` in seconds, `trial_type` (ASCII label), and numeric `surprisal`. Keep this onset origin when binning events. Rows may overlap and may be out of time order. At least one event occurs.
- UTF-8 tables have named tab-separated columns in any order. From the N confounds rows, read the six raw estimates `trans_x, trans_y, trans_z` (mm) and `rot_x, rot_y, rot_z` (radians), in this order in the design. A literal `n/a` in any of these six estimates, including row 0, raises `ValueError`. All other motion estimates used in the design are finite. Ignore extra columns and their column metadata in the confounds JSON. Derivative, framewise displacement and DVARS columns can start with `n/a` because the first volume has no predecessor. Keep that acquisition in the fit.

## Design

Let dt=TR/M. There are NM microtime bins. Bin j is the half-open interval [j dt,(j+1) dt). For each trial type (sorted by ASCII name), make two neural time series, base and modulation. The amplitudes for an event are 1 and its surprisal minus the **unweighted arithmetic mean for all event rows of its own type**, including rows outside the scan. A positive-duration event contributes its amplitudes times the fraction of the bin covered by [onset,onset+duration). A zero-duration event contributes its amplitudes once to bin floor(onset/dt). Sum overlapping contributions. Discard any contributions outside the run before convolution.

Sample a double-gamma HRF at k dt for integer k≥0 with k dt≤32 seconds. Use g(s,t)=t^(s-1) exp(-t)/(s-1)! for t≥0. Set h[k]=g(6,k dt)-g(16,k dt)/6, then divide all samples by their sum. Convolve each neural series with h (causal discrete sum, zero past, no other dt factor) and take samples at j=iM+r, i=0,…,N-1.

Start the design with the base and modulation columns for each type, in adjacent pairs named `<type>` and `<type>:pm`. Append cosine columns `dct1` through `dctK`, K=min(N-1,floor(2 N TR / H)). Column k has value sqrt(2/N) cos(pi (i+0.5) k/N) at row i, k starts at 1. Append the six named motion columns in the order above and finally `intercept` (ones). Use these values without further transformations.

## Fit and contrasts

`contrasts` is an insertion-ordered dict mapping a contrast label to a dict of design-column names and real weights. Missing columns in a weight dict have weight zero. An empty outer dict requests zero contrast rows. `noise` is `"ols"` or `"ar1"`. Apart from the specified missing-motion error, inputs are valid, with distinct column names, full-rank designs with P<N columns, nonzero contrast vectors and positive residual variance. Numeric outputs are compared in float64 at rtol=2e-7, atol=2e-8.

Fit OLS to each column y of BOLD using the complete design X. For OLS output, rho=0 for every voxel. For AR(1), compute e=y-X beta_OLS **separately for each voxel** and rho=sum(e[1:] e[:-1])/sum(e[:-1]²) (zero for zero denominator). Clip rho to [-0.8,0.8]. Perform one refit. Multiply row 0 of both X and y by sqrt(1-rho²). For each later row i, subtract rho times the original preceding row from the original row, for both X and y. Denote the resulting design and response by Z,w (X,y for OLS).

Use least squares on Z,w for beta. Set s²=sum((w-Z beta)²)/(N-P) and C=(ZᵀZ)^(-1). Each coefficient t is beta[j]/sqrt(s² C[j,j]). For a contrast row c, its effect is c beta and its t is the effect divided by sqrt(s² c C cᵀ).

Return a dict with these keys. Numeric matrices keep both axes even for one voxel or one contrast.

| Key | Contents |
|---|---|
| `names` | list of P design column names |
| `design` | original unwhitened X of shape (N,P) |
| `rho` | shape (V,) |
| `beta`, `t` | (P,V) for the selected noise model |
| `effects`, `contrast_t` | (number of contrasts,V), in input contrast order |

The bundled `demo/` run is a calibration fixture. Keep it and the visible test intact.
