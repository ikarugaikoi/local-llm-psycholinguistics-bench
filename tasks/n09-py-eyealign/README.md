# Assign fixations in a Japanese reading display

Implement `place` and `assign` in `eyealign.py` using the Python standard library. Run `python3 test_eyealign.py`. Keep the two UTF-8 JSON recordings and the test unchanged. All inputs satisfy the rules below.

A passage is a list of paragraphs. Each paragraph is a list of nonempty bunsetsu strings in logical order. Number the regions **globally** from 0 and the Unicode code points **within each region** from 0. Each code point, including a space, uses exactly one cell. There are no embedded line breaks. The grid is a dictionary of integers. `cols` is the positive regular capacity, `indent` (0 through cols−1) is the number of unowned leading cells on the first row of each paragraph. Coordinates are pixels; `left, top` give the top-left corner, `width, height` are positive cell dimensions, `pitch >= height` is the row-to-row vertical distance, and `slack >= 0` is the extra tolerance for a measured line hint.

## Typesetting

`place(grid, paragraphs)` returns a list of rows (lists). An indented cell is `None`; an occupied cell is `(region, offset)`. End each row after its last actual cell; do not pad it. Each paragraph starts a new row, even an empty paragraph (its only cells are indentation). No paragraphs gives no rows.

Fill in reading order across region boundaries; split regions freely. If the current row has exactly `cols` cells and the next character is one of `、。，．！？）」』】`, append it in the one hanging cell (column `cols`). In every other overflow case start an unindented row before placing that character. A second overflow punctuation mark therefore starts a row. Do not start a new row solely because the last character filled a row.

## Projection and pass labels

`assign(grid, paragraphs, fixations)` returns `(hits, totals)`, two lists. Fixations arrive in time order as `(x, y, duration_ms, line)`; JSON arrays are equally valid. Pixels and positive durations are integers. For unhinted fixations (`line is None`), only the band's half-open interval [row top, row top + height) hits that row. Gaps and pixels outside all bands miss. A supplied integer line is a zero-based tracker hint. Use **only that row**, and only if it exists and y is in [row top − slack, row top + height + slack). A hint can win even when y lies in another band. In either case the x interval of each cell is half-open, starting at `left + column * width`. Indentation, the unprinted end of a short row and points outside the printed cells miss. The hanging cell has its own full width.

Emit one hit triple per fixation. A miss emits `(None, None, "off")` and has no effect on the reading history. A hit emits `(region, offset, phase)`. Maintain the greatest region reached so far. First arrival at a new maximum opens its first pass (`"first"`), which continues through consecutive on-text fixations in that region. An on-text move to any smaller region closes that pass and counts as `"regression"`, including moves forward that remain below the maximum and first visits to skipped regions. A revisit at the current maximum after such a departure is `"return"` until a new maximum opens a first pass. Multiple physical rows of a region share one history.

Return one totals triple `(first_ms, regression_ms, return_ms)` for every region in order, including zeros for unvisited regions. Off-text durations do not contribute. The two recordings share passage IDs: `pages.json` contains grid settings and segmented text, and `fixations.json` contains the matching tracker samples.
