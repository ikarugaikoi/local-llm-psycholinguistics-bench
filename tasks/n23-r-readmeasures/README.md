# Reconstruct a region report

Implement `reading_measures(plan, events)` in `measures.R` using base R. Run `Rscript test_measures.R` and leave the test unchanged. The report is used to estimate skipping and first-pass regression-out probabilities across trials. Return one trial-level indicator for each observable decision.

`plan` is a data frame with character columns `subject, trial` and positive integer `n_region`. Each subject/trial pair is unique; a trial name may recur under another subject. `events` is a possibly shuffled data frame with character `subject, trial, kind` and numeric `start, end, region`. Within each pair use increasing **start** time. Intervals are [start, end) in whole milliseconds and have positive duration. Clock gaps contribute nothing. A `fix` has an integer region between 1 and the planned region count, inclusive. A `blink` or `loss` has NA region. Those are the only three kinds.

Raise an R error for an event referring to an unplanned pair or for overlapping intervals (of any kind) within one pair. Touching intervals and concurrent events in different trials are valid. Inputs otherwise meet the schema, including when either table has zero rows.

Return a data frame in plan row order, then increasing region order, including every planned region even on trials with no events. Columns in order are `subject, trial, region, first_fix, gaze, go_past, total, reg_out, skipped`. Identifiers are character, the remaining columns are integer or double. Use numeric NA for an unknown or inapplicable measure. Row names do not matter.

- **Total reading time** is the sum of all observed fixation durations on the region, including after track loss or a later regression. With no fixations it is zero.
- Ignore blinks entirely in every measure. They contribute no time and do not split a run. A `loss` makes the intervening reading path unknowable. Compute first-pass measures using only events before the **first loss** in each trial. Already established results stand; total time still uses the whole trial.
- For region r, the gate is the first fixation reaching **r or any later region** in that pre-loss history. If no such fixation exists, `skipped` and all other first-pass measures are NA, including at normal trial end. If the gate overshoots r, `skipped = 1` and the remaining first-pass measures are NA, even if r is fixated later. If it lands on r, `skipped = 0` and `first_fix` is that fixation's duration.
- **Gaze duration** sums the initial run on r from that gate through the last fixation before the first exit to either side. If normal trial end finishes the run, report its observed sum. If track loss interrupts the run before an exit, report NA.
- **First-pass regression-out** (`reg_out`) is 1 when that first exit lands to the left of r and 0 when it lands to the right. It is NA when there is no observed exit before loss or end.
- **Go-past time** sums the durations of all fixations starting at the gate through the last fixation **before the first later fixation strictly right of r**. Include regressions to earlier regions and revisits to r, excluding blinks, clock gaps, and the fixation that crosses the right boundary. Without that crossing before loss or end it is NA.

For example, region order 1, 3, 2, 3, 4 with durations 80, 100, 50, 70, 90 gives region 3 a gaze of 100, go-past of 220 and reg_out of 1. Region 2 was skipped on first pass and its total is 50.
