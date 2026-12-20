# Live concordance coverage at the annotation desk

As transcript cards arrive, an annotator checks whether lemma labels in the most recent stretch have independent corroboration. A correction may withdraw several whole cards before transcription resumes. Implement `replay(events)` in `coverage_log.py` using the Python standard library. Run `python3 test_coverage.py` and leave the test unchanged.

Start each call with an empty ordered stack of cards. Events are tuples in chronological order.

- `("file", labels)` appends one card. The list of Unicode string labels is already annotated. Compare exact Python strings, including empty strings, without normalizing. A label counts **once per card** even when repeated on that card. An empty card occupies one position.
- `("withdraw", n)` removes the last n cards permanently. n is an integer from zero through the current depth. Later filings may reuse those positions with different labels.
- `("inspect", w)` surveys the last min(w, depth) cards of the current stack. Report a triple of numbers of **distinct labels** occurring on exactly one, exactly two, and at least three cards respectively within that window. Count no absent labels. A zero-width or empty survey gives `(0, 0, 0)`.

Return a list of integer triples in inspection order. Inputs are valid, w is a nonnegative integer, and the event list may be empty. For example, filing `["波","波","島"]`, `["島"]`, and `[]` then inspecting width 2 gives `(1,0,0)`. Withdrawing the empty card and inspecting width 2 gives `(1,1,0)`.

The desk can replay a list of up to 65,000 events with at most eight label mentions per card. Window widths can exceed the stack depth. The timed replay must finish within **2 seconds** on the benchmark machine. The workload interleaves filings, corrections and thousands of broad inspections; all answers are checked.
