# Character spans in a reading trace

Complete all twelve theorems in `Trace.lean` using Lean 4.36.0 and its core library. Each entry in a trace gives the width of an annotation in character positions. A width of zero marks an event at a boundary. Such an event occupies an entry in the trace even though it owns no characters.

## Coordinates

`stops s ws` lists absolute right endpoints from origin `s`. The origin itself is omitted unless it is also an endpoint. `widths s es` differences successive endpoints starting at `s`, using natural-number subtraction. `owner p ws` takes a position relative to the start of the trace and returns the zero-based index of its containing half-open span, or `none` for a position beyond the last character.

For widths `[2, 0, 3]` at origin 7, the endpoints are `[9, 9, 12]`. Relative positions 1 and 2 belong to entries 0 and 2 respectively. Relative position 5 has no owner.

## Packets

A packet contains up to `extra + 1` consecutive entries. Every packet except possibly the last is full. Empty input produces no packets. The same grouping is used for widths and absolute endpoints. In the example, with `extra = 1`, the width packets are `[[2, 0], [3]]` and the endpoint packets are `[[9, 9], [12]]`. The packet ends are 9 and 12.

## Submission

Edit only `Trace.lean`. The theorem statements in that file are the specification, including all binders and hypotheses. Preserve the import, namespace, four definitions (including termination clauses), and all twelve named theorem statements. Keep the four definitions in their supplied order at the start of the namespace. Whitespace and ordinary comments may change. You may add ordinary helper theorems and definitions inside the namespace after the four definitions. Keep the file to these declarations and their proofs.

Use core proof terms and tactics. Every proof must compile, and its transitive axioms must be a subset of `propext`, `Classical.choice`, and `Quot.sound`. Finish every placeholder. The completed submission may not use `sorry`, `admit`, new axioms, `native_decide`, `implemented_by`, `extern`, unsafe code, debug options, custom syntax or tactic implementations, or elaborator scripts.

Run the visible check from this directory.

```sh
python3 test_trace.py
```

The whole file must elaborate. While working, you can leave placeholders in proofs outside the visible subset. The command prints `ALL PASS` when `stops_length`, `widths_stops`, `owner_empty_span`, and `packets_head` pass their axiom checks. The final grade requires all twelve original theorems.
