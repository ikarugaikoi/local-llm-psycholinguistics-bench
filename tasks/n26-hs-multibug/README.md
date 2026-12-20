# Repair the reading-time export pipeline

A lab merges eye-tracker files before computing region-level reading measures.
Four regressions in the ingestion and aggregation code affect published exports.
Repair Decode.hs, Regions.hs, Measures.hs and Report.hs as needed. Preserve their
public functions and signatures. TapeTypes.hs defines the shared types and
LongForm.hs is a downstream consumer. Keep those two files verbatim. Use only
base and containers. Run `runghc Test.hs`.

## Input and diagnostics

`analyze :: [Region] -> String -> Either Fault [Trial]` is the pipeline entry.
First validate the layout from left to right. Reject the first region with an
empty label, a repeated label or start >= limit, as BadLayout with its zero-based
index. Every region's label is literal. An empty layout is valid.

The first physical line must be the five tab-separated header fields
`participant`, `trial`, `onset`, `duration`, `x`, in that order. Otherwise
return BadHeader. Split on LF, strip one trailing CR per physical line, and
ignore empty lines only after the header. No final newline is required.
Each remaining row has exactly five tab-separated fields, including any empty
fields. There is no trimming, quoting or unescaping of input fields.

Validate nonempty rows in file order. Report BadRow with the physical line
number (header is line 1) and the first applicable error in this order.

| Field tag | Valid input |
|---|---|
| Arity | Exactly five fields |
| Participant | Any nonempty string |
| TrialId, Onset | One or more ASCII decimal digits |
| Duration | One or more ASCII decimal digits, numeric value strictly positive |
| Column | A dot means off-text. Otherwise use one or more ASCII decimal digits, optionally preceded by a single minus sign. |

Use unbounded integers. Leading zeroes are legal. Each numeric field must match
its entire grammar. Decode.decode returns samples in file order.

## Grouping and assignment

A recording key is (participant, numeric trial). Report every observed key,
even if all samples are off-text. Sort trials by the derived Ord on Key
(participant, then numeric trial). Within each recording sort by increasing
onset, retaining file order for ties. Sum the supplied durations even when
clock intervals overlap. Measures.measureTrial accepts samples already in
chronological order.

A sample at column x hits regions with start <= x < limit. Regions.locate
returns the zero-based rank of the narrowest hit, breaking width ties by layout
order. Return Nothing for a miss or dot. Declaration order, including for
nested or out-of-coordinate-order regions, is reading order.

## Reading measures

For each recording, remove misses and off-text samples before measuring. They
contribute no time and never split a visit. A visit is a maximal contiguous run
of assigned samples of one rank. Produce one Measure per declared region in
layout order, including regions with zero fixations.

- fixations counts samples at the target. totalTime sums all their durations.
  entries counts visits to the target across the whole recording.
- Find the first assigned sample whose rank is at least the target rank. If it
  is absent or its rank exceeds the target, firstPass and goPast are both Nothing.
  A later regression into a skipped region still counts toward totals.
- Otherwise firstPass is Just the sum of the entire initial target visit.
  Starting at that same arrival, goPast sums **all** assigned durations up to,
  but excluding, the first subsequent sample strictly to the right in reading
  order. Include regressions and returns. If the trial ends before such an exit,
  goPast is Nothing, even when firstPass is available.

For example, visits B(10), A(7), B(3), C(4) in layout order A, B, C give
B two entries, total 13, firstPass 10 and goPast 20. A was skipped in first
pass. C's goPast is censored. The supplied LongForm client turns these trial
tables into long-form and quality-control TSV exports.
