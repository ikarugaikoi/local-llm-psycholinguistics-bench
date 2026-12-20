# Backtracking in a gaze window

A reading lab needs a rolling measure of how much the eye doubled back. The implementation in `TraceWindows.jl` and `window_kernel.jl` is correct but too expensive for the online analysis loop. Refactor it using only Julia standard libraries. Run `julia visible.jl` and leave the tests intact. You may replace both source files, the workspace representation and the private helper functions.

Preserve these public calls in module `TraceWindows`:

```julia
ws = WindowWork(capacity::Int)
backtrack!(out::Vector{Int64}, x::Vector{Int32}, line::Vector{Int32}, w::Int, ws::WindowWork)
```

At sample i consider the most recent **w samples ending at i**, including sample i. If there are too few samples, or a line-label change occurs within that window, write `-1` at `out[i]`. Reappearance of an earlier line label starts a new contiguous run. Otherwise, for window positions a through i write

```
sum(abs(x[j] - x[j-1]) for j = a+1 through i) - (maximum(x[a:i]) - minimum(x[a:i]))
```

Evaluate differences, ranges and totals in Int64. Coordinates may use the full signed Int32 range. A length-one window scores zero and a window wider than the trace gives all -1. For example, positions `[4, 9, 7, 8]` on the same line with width 3 give `[-1,-1,2,1]`. All tested sums fit in Int64.

Return the caller's output vector itself, overwriting every element. Preserve the input coordinates and labels. Vectors passed in one call have separate storage. A workspace must support repeated calls with different inputs, lengths up to capacity (including zero) and widths. Reject a negative capacity or a nonpositive width with `ArgumentError`. Reject unequal vector lengths or a workspace smaller than the trace with `DimensionMismatch`. Error cases are tested independently. Check preconditions before writing any output.

## Measured contract

Construction may allocate. Once warmed up, a valid `backtrack!` call on these concrete vector types must allocate **zero heap bytes**, including when the width or length changes. The inner call uses only caller-owned storage and the supplied workspace. The visible test allows a small allocation budget as a smoke test.

On 32,768 samples with multi-thousand-sample line runs and width 2,048, the warmed call must run at least **12× faster** than a type-stable Julia baseline which rescans each valid window in a single scalar pass, tracking extrema and distance together. The hidden test compares the best of five warmed timing batches for each function on the same data, averaging over calls within each batch. Compilation, workspace construction, input generation and answer checking are outside both timed regions.
