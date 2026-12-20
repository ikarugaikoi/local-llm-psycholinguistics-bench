# Build the nuisance design for a reading run

Implement `select_confounds(tsv_path, json_path, strategy)` in `confounds.py`. A lab wants to apply the same nuisance-regression policy to different reading runs before fitting a first-level GLM. Runs have different numbers of principal components, cosine terms and censored volumes. Use Python 3.12 with its standard library and NumPy. Run `python3 test_confounds.py`. Preserve the test and the two supplied example data files.

## Inputs

The first two arguments are paths (strings or pathlib Paths) to one synthetic fMRIPrep confounds TSV and its matching JSON sidecar. The example is under `derivatives/fmriprep/sub-01/func/`. Session datasets add `ses-YY/` between subject and `func/`. The shared filename stem has the form `sub-XX[_ses-YY]_task-ZZ[_run-N]_desc-confounds_timeseries`, with brackets marking optional entities. Use the files supplied in the call.

The tab-separated header has unique names. There is one row per acquired volume, starting with volume 0. The UTF-8 JSON object maps names to metadata. TSV column order and JSON key order have no significance. All files are rectangular and nonempty. Numeric cells contain finite numbers or the literal `n/a`. Validate only columns used by the strategy, across **all original rows**, even ones later dropped. In volume 0, replace `n/a` by 0 in derivative columns (including squared derivatives), `framewise_displacement`, `dvars` and `std_dvars`. In any other used cell, `n/a` raises `ValueError`. Preserve finite first-row values.

The third argument is a dict with the following optional keys. Inputs conform to the types and ranges below. You need only handle the request and data errors specified here. Each call describes a single run.

| Key | Value | Default |
| --- | --- | --- |
| `motion` | integer, one of 0, 6, 12, 24 | 0 |
| `signals` | dict from any of `white_matter`, `csf`, `global_signal` to `"basic"`, `"derivative"`, `"square"` or `"full"` | {} |
| `acompcor` | null or a dict with `masks` and one selection limit (below) | null |
| `tcompcor` | null or a dict with one selection limit | null |
| `cosine` | boolean | false |
| `non_steady_state` | boolean | false |
| `scrub` | dict of censor settings (below) | {} |
| `mode` | `"drop"` or `"spike"` | "drop" |
| `min_clean` | integer ≥ 1 | 1 |

## Assemble columns in this order

1. **Motion.** Process bases `trans_x, trans_y, trans_z, rot_x, rot_y, rot_z` in that order. Motion 0 selects none. Model 6 selects the base alone, 12 selects the base and its first derivative, and 24 selects the base, derivative, square and squared derivative. Finish each base before starting the next.
2. **Signals.** Process requested bases in the order `white_matter, csf, global_signal`. For each base, `basic` selects the base alone, `derivative` the base and derivative, `square` the base and square, and `full` all four terms in the same order as motion 24. The suffixes for the four terms are the empty string, `_derivative1`, `_power2`, and `_derivative1_power2`. Read each selected column from disk at its exported precision. Computing a difference or a square from a rounded base can change its value.
3. **Anatomical CompCor (aCompCor).** A selection limit is either `"count": k` for an integer k ≥ 1, or `"variance": x` for 0 < x ≤ 1. The nonempty `masks` list has distinct entries from `CSF`, `WM`, `combined`. The combined decomposition can only be requested alone. Mixing it with a separate tissue mask raises `ValueError`. For separate masks, process CSF then WM, skipping any unrequested mask regardless of list order. Apply the limit **independently to each requested decomposition**.
4. **Temporal CompCor (tCompCor).** Use the same selection-limit rule on a single temporal decomposition.
5. **High-pass cosines.** If `cosine` is true, include every `cosine_NN` in increasing suffix order. Zero matches is fine.
6. **Censor spikes.** Append these only in spike mode, as defined below.

Here `NN` denotes exactly two decimal digits. Anatomical and temporal TSV component names are `a_comp_cor_NN` and `t_comp_cor_NN`, respectively. The sidecar fields for each component are `Method` (`aCompCor` or `tCompCor` respectively), `Mask` (CSF, WM or combined for anatomical, temporal for temporal), numeric `SingularValue`, `VarianceExplained`, `CumulativeVarianceExplained`, and boolean `Retained`. Sidecars can also document components with no TSV column. Use only matching TSV columns whose `Retained` is true. Within each decomposition use increasing numeric suffix order. For a count take the first k eligible columns. For variance take the **shortest nonempty prefix** whose last component's stored `CumulativeVarianceExplained` is ≥ x. Compare the stored fractions directly, including equality. Raise `ValueError` if any requested decomposition falls short.

## Censor on the original volume grid

The `scrub` keys `fd`, `dvars` and `std_dvars` are nonnegative thresholds or null (default null). They address `framewise_displacement` in mm, raw DVARS and standardized DVARS respectively. A volume is a motion seed if **any** enabled value strictly exceeds its threshold. An absent or null threshold disables that metric. Ignore precomputed `motion_outlier_NN` flags.

1. For each motion seed i, mark volumes i − `before` through i + `after`, inclusive. Both settings are nonnegative integers defaulting to 0. Clip to the original run and expand only from the original seeds.
2. If `non_steady_state` is true, add every row with a 1 in any `non_steady_state_outlier_NN` column. These columns contain 0/1. Zero matching columns is fine. These marks do not seed further expansion.
3. Examine maximal consecutive blocks of still-unmarked rows, including blocks at the start and end. Mark a whole block if its length is **strictly less** than `scrub.min_segment` (integer ≥ 1, default 1). The remaining unmarked rows are clean. Raise `ValueError` if their number is below `min_clean` in either mode.

For example, in an 8-volume run a motion seed at 5 with `before=1, after=0` marks 4 and 5. A non-steady-state flag at 0 also marks 0. With `min_segment=3`, the final two-volume block is too short, so the clean indices are [1, 2, 3].

## Return value

Return a tuple `(matrix, names, sample_mask)`.

- `names` is a Python list of column names in the order above.
- `sample_mask` is a one-dimensional NumPy integer array giving each output row's **original zero-based index**, in order.
- `matrix` is a NumPy float64 array of shape `(len(sample_mask), len(names))`. Return selected values without scaling, centering or an intercept. In drop mode keep only clean rows. In spike mode keep **all** rows and append one one-hot column per marked volume in increasing original index order. Name it `scrub_` followed by its index in decimal padded to at least four digits (e.g. `scrub_0007`). No marked volumes means no spike columns. A zero-column design is valid.

Any explicitly needed motion, signal or enabled metric column missing from the TSV raises `ValueError`. Metadata for TSV components and its fields are well formed. Other columns and sidecar entries may be ignored. Error messages are up to you.
