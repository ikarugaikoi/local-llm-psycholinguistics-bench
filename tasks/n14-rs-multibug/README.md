# Repair the fixation book

This crate backs a binocular trial-replay editor. Annotators report adjacent
fixations leaking into selections and inconsistent results after corrections.
Repair the existing implementation in `src/book.rs`, `src/index.rs` and
`src/report.rs`. Preserve the public API, the types in `src/model.rs`, the
crate root, Cargo files and tests. Use the standard library.
Run `cargo test --offline --test visible -- --nocapture`.

## Records and transactions

A new or default `Book` is empty. A fixation has a globally unique `u64` ID,
trial number, eye and half-open signed microsecond span `[start, end)`.
All `i64` timestamps and all IDs, including both extremes, are supported.
`get` returns the current row for an ID, `len` counts live IDs and `is_empty`
tests that count. Cloning a book takes an independent snapshot.

`apply(&[Edit])` processes edits in slice order as one transaction.
`Put` inserts or fully replaces the ID, including its trial and eye.
A span with `end <= start` is rejected with `Problem::EmptyOrReversed(id)`.
`Remove` erases a row and rejects a missing ID with `Problem::Missing(id)`.
A later put may reuse a removed ID. An empty batch succeeds.
Return the first error as `Rejected { at, problem }`, where `at` is the
zero-based edit index. On failure the whole book, including all query
results, reverts to its state before the batch.

## Queries

`hits(trial, eye, window)` returns every current row in that trial whose span
has **positive-length** intersection with the window. `Some(eye)` selects
only that eye and `None` selects both. Empty or reversed windows have no hits.
`at(trial, eye, tick)` selects rows containing that instant with the same eye
filter. Each result is an owned copy of the original, unclipped row, occurring
once. Both methods order by ascending **(start, end, id)** across selected eyes.

## Reports

`summarize` uses the same selection as `hits` and clips all selected spans to
the window. It returns the count of hits and two exact dwell totals in ticks
(`[left, right]`, counting overlaps with multiplicity within each eye).
`covered` is the length of the union across the selected eyes.
`gaps` lists maximal positive-length uncovered spans in increasing time order,
including leading and trailing gaps. Touching spans leave no gap.

For a valid window with no observations, the entire window is the single gap.
For an empty or reversed window, return zero counts and lengths and no gaps.
For example, left spans [1,5) and [3,6) and a right span [6,8) queried in
[2,9) give three hits, dwell [6,2], covered 6 and one gap [8,9).

`timeline(trial, window)` partitions the whole valid window into maximal
contiguous segments of constant eye availability. Each segment is labelled
`Eyes::Neither`, `Left`, `Right` or `Both` according to whether at least one
current fixation covers that instant in each eye. Include uncovered segments,
coalesce adjacent equal labels, and return segments in time order. An invalid
window has an empty timeline.

The grader checks `Cargo.toml`, `Cargo.lock`, `src/model.rs` and `src/lib.rs` byte for byte.
