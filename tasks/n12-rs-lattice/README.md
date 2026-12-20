# Reading lattice

A concordance editor wants to show alternative segmentations of the same line.
Implement `segment(text: &str, k: usize) -> Vec<Path>` and `best(text: &str) -> Path`
in `src/lib.rs`. Keep `src/model.rs`, both data files, Cargo files and tests
intact. Use the standard library and run
`cargo test --offline --test visible -- --nocapture`.

Return up to `k` different complete paths, best first. The supported range is
0 through 8. For zero return an empty vector. For positive k, the empty string
has one empty path. `best` returns the same path as rank one. Each token stores
half-open UTF-8 **byte** offsets into the original string.

At every Unicode scalar boundary with text remaining, consider all matching
dictionary rows, including duplicates. The UTF-8 file `data/lexicon.tsv` has
no header. Each line contains a surface, left ID, right ID and signed word cost
in tab-separated columns. Known tokens carry `Some(row_number)`, counting from
1. Match literally, including case. If any row matches here, these rows are the
only outgoing tokens.

When no row matches, classify the first scalar using the table below. Offer a
token for **each** nonempty prefix of consecutive scalars in its class, up to
the listed cap. A later dictionary match inside that run does not interrupt it.
For “other”, offer just the first scalar. Unknown tokens carry `None`, use the
listed ID as both left and right ID, and cost `base + step * length_in_scalars`.

| Class | ID | Cap | Base | Step |
|---|---:|---:|---:|---:|
| ASCII letters, either case | 3 | 3 | 4 | 1 |
| ASCII digits | 4 | 3 | 3 | 2 |
| U+3041 through U+3096 inclusive | 2 | 2 | 5 | 1 |
| Every other scalar (including whitespace) | 5 | 1 | 7 | 0 |

Add every word cost and every connection cost. The headerless 6 by 6 file
`data/connection.tsv` is indexed **row = previous right ID, column = next left
ID**, both zero-based. BOS has right ID 0 and EOS has left ID 0. Include the
BOS-to-EOS connection for the empty path.

Order complete paths by ascending total cost. On a tie, compare tokens from the
start, stopping at the first difference. At that boundary prefer a smaller
dictionary row number, or for two unknown tokens prefer the longer one.
Known and unknown never compete at the same starting position. Distinct rows
give distinct paths even if every other column agrees.

The editor decodes batches of long ambiguous lines. In the default Cargo test
profile, allow 8 seconds total for a batch of up to four `segment` calls with
k at most 4, up to 10,000 Unicode scalars per line and up to 20,000 across
the batch. Timing starts after compilation. Inputs can have exponentially
many complete paths, including paths tied at the same total cost.

The grader checks `Cargo.toml`, `Cargo.lock`, `src/model.rs`, `data/lexicon.tsv` and `data/connection.tsv` byte for byte.
