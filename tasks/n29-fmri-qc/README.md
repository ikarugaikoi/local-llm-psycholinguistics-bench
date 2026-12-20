# Motion QC across reading sessions

Implement `summarize_qc(root, output_csv)` in `qc.R` using base R. Run `Rscript test_visible.R`. The lab wants one CSV row per complete run so that staff can audit both the censor mask and participant retention.

## Discover runs

Give `root` as the BIDS dataset root. Search its `derivatives/fmriprep/` directory. For a sessionless acquisition the pair looks like this, relative to that directory:

    sub-S/func/sub-S_task-T_run-R_desc-confounds_timeseries.tsv
    sub-S/func/sub-S_task-T_run-R_space-MNI152NLin2009cAsym_desc-preproc_bold.tsv

For a session, both files sit in `sub-S/ses-E/func/` and both stems start with `sub-S_ses-E_task-T_run-R`. S, E and T are nonempty lowercase ASCII alphanumeric labels. R is a positive decimal integer (at most six digits, leading zeros allowed). Pair on the exact acquisition stem, including run padding, and require folder and filename entities to agree. Use only the indicated space and descriptions. The confounds file applies to the acquisition and has no space entity. The lab exports masked preprocessed BOLD series as a TSV to make the voxel data readable in base R.

Ignore incomplete pairs and all other paths, including other spaces, extra entities, JSON sidecars, HTML reports, `figures/`, `log/`, and `*_desc-brain_mask.nii.gz`. Valid pairs have unique numeric run numbers within (S,E,T). Use unprefixed S,E,T and numeric R in the output, with an empty session field for the sessionless layout. Sort rows by S, E (empty first), T in ASCII order, then R numerically.

## Run metrics

Both files are headered tab-separated tables with the same N≥2 rows in acquisition order. Read the six finite confounds columns by name in any column order. Translations (`trans_x, trans_y, trans_z`) are in mm and rotations (`rot_x, rot_y, rot_z`) are in radians. At volume 1 set FD=0. At each later volume FD in mm is the sum of absolute successive translation differences plus 50 times the sum of absolute successive rotation differences (50 mm head radius).

Recompute FD from these six columns and standardized DVARS from the voxel series below. The exported `framewise_displacement` and `std_dvars` may use another radius or signal normalization. Ignore their stored values and other confounds, including derivatives. The literal `n/a` in the first row of derivative, FD and DVARS columns marks the absence of a preceding volume. Keep that row when computing differences and censoring.

Each voxel-table column is a signal. Retain a column only if all N values are finite and its sample SD (denominator N-1) is positive. Exclude an entire column if it contains NA, NaN or infinity. For each retained column divide successive differences by **that column's own full-run SD**. Standardized DVARS at t>1 is the square root of the mean squared standardized difference across retained voxels at that time. Set it to zero at t=1 and everywhere if no voxel survives. Both mean FD and mean standardized DVARS in the CSV exclude the first volume. Compute these means before censoring.

A seed is any volume with FD>0.5 mm **or** standardized DVARS>1.5. Censor the seed, its one preceding volume and its two following volumes, clipped to the same run. Expand original seeds once. In the `censor` field write one character per volume in acquisition order, 1 for censored and 0 for kept, with no separators.

Set `run_exclude` to 1 if fewer than five volumes are kept **or** strictly more than 40% are censored. For each subject, pool runs across sessions and tasks. Count only runs with run_exclude=0. Set `subject_exclude` to 1 on every row for that subject if fewer than two such runs remain **or** their combined number of kept volumes is below 14.

## CSV

Write a header, then one row per paired run with exactly these columns in this order:

    subject,session,task,run,n_vol,n_vox,mean_fd,mean_std_dvars,censor,n_keep,run_exclude,subject_exclude

`n_vox` counts retained voxel columns. Flags are integers 0/1. Write enough digits for absolute or relative error ≤1e-8 in the means. Normal CSV quoting is accepted. If no runs match, write just the header. The caller supplies an existing parent for the output. Contents of valid pairs follow the data contract above. The visible test creates its own small derivatives tree.
