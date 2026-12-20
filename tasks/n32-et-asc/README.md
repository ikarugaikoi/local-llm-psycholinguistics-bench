# From a tracker export to a fixation report

A Japanese reading experiment recorded horizontal lines of text. Between pages the operator sometimes recalibrated, changed the recorded eye, or repeated an item. Implement `asc_report.py` in Python 3.12 (standard library). Running `python3 asc_report.py recording.asc` must read the named UTF-8 file and replace `fixations.csv` in the **current working directory**. Exit with status 0 for all inputs described here, including an empty export. Run `python3 test_visible.py` to check your work. Leave the tests and the supplied recording `reading.asc` intact.

## ASC dialect

This is the export dialect used by this experiment. Read in file order. Split lines on whitespace. Keywords are case-sensitive. Skip blank, unrecognized and malformed lines completely, leaving parser state untouched. Timestamps, durations and result codes are unsigned ASCII integers. Times and durations are in milliseconds. A coordinate is a signed pixel value matching `-?[0-9]+(\.[0-9])?`. Telemetry numbers (rate, pupil, amplitude, peak velocity) have the same syntax but allow one to three digits after a decimal point. All numbers have at most nine digits before the point. A single dot denotes a missing value **only** where permitted below.

* `SAMPLES GAZE eyes RATE hz` declares the layout. The eye tokens are exactly `LEFT`, `RIGHT` or `LEFT RIGHT`, in that order for binocular data. The rate is positive. Ignore any fields after the rate. Valid declarations occur between trials, persist until replaced, and default to LEFT at the start of the file.
* A sample is `t x y pupil` for one eye or `t lx ly lp rx ry rp` for both. The declaration determines the column order. One literal status token `...` may follow. Any of the three values per eye can be a dot. A malformed field or wrong field count invalidates the **whole row**. A syntactically valid row gives one vote to each eye having both coordinates and a strictly positive pupil. Count duplicate sample rows separately.
* `EFIX E s e dur x y pupil`, `ESACC E s e dur sx sy ex ey amp peak` and `EBLINK E s e dur` are end records. Here `E` is L or R, and the endpoints `s <= e` are inclusive. The printed duration must parse but may disagree with the endpoints. Each coordinate and telemetry field may be a dot. EFIX needs both coordinates to yield a fixation, even when its pupil is missing or zero. ESACC needs only the interval once its fields parse. Start records (`SFIX`, `SSACC`, `SBLINK`) are informational. An end record counts even if its start record is absent.
* The supported `MSG` records appear below. All supported records have the exact field counts described, apart from the explicit allowances for status and configuration tails. Headers, `EVENTS` declarations, other messages and vendor diagnostics may occur anywhere.

## Which records belong to a trial

`MSG t TRIALID id` opens a new trial and discards any unfinished one. Each id is one token of UTF-8 text. Repeated ids designate separate trial occurrences. The first valid `MSG t DISPLAY_ON c1 ... cK` in that trial supplies the onset and the nominal line centres from top to bottom. There are 1–6 strictly increasing **integer** pixel coordinates (signed, same digit bound). Later display messages in the same trial have no effect. A valid `MSG t RECALIBRATE` discards any unfinished trial. The sample declaration survives. Discard unfinished work at EOF.

`MSG t TRIAL_RESULT code` closes the open trial. Emit it only if the code is 0 and the timestamps satisfy `TRIALID <= DISPLAY_ON < TRIAL_RESULT`. Ignore records outside an open trial except for configuration and a new opener. Clock values can restart between trials. Within a trial the file positions of the opener and closer determine membership, even for a delayed or out-of-order record. Apply the time window **after** finding its two boundaries.

1. Use the half-open interval `[onset, result)`. Count sample votes inside it. A positioned EFIX is eligible only when its entire closed interval lies inside. For each declared eye, count eligible fixations **before blink filtering**. Choose one eye for the entire trial by most sample votes, then most eligible fixations, then L. Use only the chosen eye even if its final report is empty.
2. For this eye, clip each blink and saccade to the integer interval `[onset, result-1]` and discard empty intersections. The mask covers every clipped blink. It also covers the **entire** clipped interval of each saccade that overlaps or touches a clipped blink (consecutive ms count as touching). These are the pseudo-saccades flanking a blink. Only contact with an original clipped blink qualifies a saccade for inclusion.
3. Drop every eligible fixation intersecting the mask, including a shared endpoint. For each remaining fixation, set `near_blink` to 1 if any timestamp in that fixation is within 8 ms of any mask timestamp, otherwise 0. For example, if the mask ends at 70 and a fixation starts at 78, the distance is 8. An empty mask yields 0 for every fixation.
4. Sort retained fixations by start, then end, then original file order. Keep duplicates. This is also their order for line fitting.

## Fit the vertical drift

Fit each nonempty retained sequence jointly. Choose one **integer** drift `d` from −24 to +24 pixels inclusive, and one line number `l[i]` (1 through K) per fixation. A positive drift means the recorded y is below the nominal centre. Minimize the sum of the position and transition costs in pixels.

* For each fixation add `abs(y[i] - (c[l[i]] + d))`.
* Between consecutive retained fixations, staying on the same line costs 0. For a change, let `h = abs(l[i] - l[i-1])`. The cost is `base + 8*(h-1)`. Use base 4 for a move to a larger line number when `x[i-1] - x[i] >= 80` (a leftward return sweep). Use base 24 for every other change, including moves to a smaller line number.

Break ties by smallest `abs(d)`, then numerically smallest `d`, then lexicographically smallest **whole sequence** of line numbers. Use exact tenths of a pixel when comparing costs. For example, centres 100 and 140 with successive points (240, 116), (100, 156) yield drift +16, lines 1 and 2, and cost 4. Trials can contain hundreds of fixations.

## CSV

Every report starts with this header, including an empty report.

```
trial,eye,start_ms,end_ms,duration_ms,x,y,line,drift_px,near_blink
```

Emit one row per retained fixation, in trial occurrence order and then in the sort order above. Copy the trial id and eye letter. Both times are relative to DISPLAY_ON. Duration is `end_ms - start_ms + 1`. Use the original EFIX means for x and y, with exactly one fractional digit and zero written as `0.0`. All remaining numeric fields are ordinary base-ten integers without padding. Use UTF-8 CSV with standard quoting, including for commas inside ids. Either LF or CRLF can end a row.
