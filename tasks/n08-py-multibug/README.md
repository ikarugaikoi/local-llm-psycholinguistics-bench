# Repair the oral-history slip index

The archive indexes a transcript for both concordance searches and hand annotation. Some search results disagree with the marked source, and frequencies change unexpectedly between speaker exports. Repair the six Python modules in `slipindex/`. Run `python3 test_slips.py`. Use the standard library and leave the tests intact.

## Archive format

`from slipindex import Corpus`. Construct `Corpus(source, lexicon)` from two in-memory values. Input strings use Unicode code points for indexing. The source has LF or CRLF line endings and an optional final line ending. Ignore empty physical lines wherever they occur. Split each other line at its **first** tab.

- A tag of `@` starts a document. Its remaining field must be nonempty, tab-free and unique in the input. Headers may be consecutive.
- A tag of `+` continues the most recent turn in the current document. Append one LF then the entire remaining field, even when empty.
- Any other nonempty tag starts a turn with that verbatim speaker name and the entire remaining field as text. Preserve whitespace, including tabs and trailing spaces. Each document numbers its turns starting at 1.
- Raise `ValueError` for a missing separator, empty tag, invalid header, turn before a header or continuation without a current turn. Empty input is valid.

`c.documents` is a tuple of document names in file order. `c.turns` is a tuple in file order with records exposing `document, number, speaker, text`. Access by an unknown (document, turn number) pair in any method raises `KeyError`.

## Segmentation and selections

Starting at the first unprocessed code point of each turn, take it and all immediately following attachments as one unit. An attachment has nonzero `unicodedata.combining(c)` or is U+FF9E or U+FF9F. For **each unit** apply `unicodedata.normalize("NFKC", unit).casefold()`. Associate every resulting code point with the full half-open raw span of its unit. Concatenate the results.

The lexicon maps already-normalized spellings to opaque string keys. Reject empty spellings, spellings containing any `str.isspace()` character, and empty keys with `ValueError` even for an empty corpus. At each search-text position skip whitespace, otherwise consume the longest lexicon spelling starting there. When none matches, consume one code point and use it as the key. Tokens can share a raw interval. `c.tokens(document, number)` returns a tuple of records with `key, start, stop`; their bounds enclose all source units they consumed. For example, with an empty lexicon the turn `ß` yields two `s` tokens, each spanning [0,1).

`c.locate(document, number, start, stop)` takes a half-open raw selection. Require integer bounds with 0 ≤ start ≤ stop ≤ raw length (inputs are integers); raise `ValueError` for bad bounds. Return `None` for an empty selection or one touching no token. Otherwise return a record with the zero-based half-open token range `first, past` of **all** intersected tokens, their enclosing raw bounds `start, stop` and that raw slice as `surface`.

## Search and statistics

- `c.find(phrase, radius=2, speaker=None)` takes a nonempty list or tuple of exact token keys. Return a list of **all** matches, including overlaps, in turn order then token-start order. Never cross a turn boundary. A supplied speaker selects its exact name. Raise `ValueError` for an empty phrase or a negative integer radius, even on an empty corpus.
- Each hit exposes `document, number, speaker, start, stop, surface, left, right`. Bounds run from the first matched token's raw start through the last token's raw stop, and surface is that verbatim slice. Left/right are tuples of up to radius adjacent token keys in reading order, clipped at turn edges.
- `c.neighbors(phrase, radius=2, speaker=None)` returns a list of records `offset, key, count` counting every occupied context slot over these hits. The immediate left and right slots are −1 and +1 respectively. Sort by increasing signed offset, decreasing count, then increasing key in Python string order.
- `c.profile(speaker=None)` returns one record per observed key in the selected turns, sorted by decreasing count then increasing key. Each exposes `key, count, documents, mean_share`. The third field counts distinct documents containing the selected key. For each archive document, divide its selected key count by its total selected token count (use zero for a document with no selected tokens). Average those shares over **all header documents**. With no observed key return an empty list. Numeric shares are compared to absolute tolerance 1e-12.

`c.export(speaker=None)` serializes the selected turns in original order, retaining all document headers. Use LF endings, tag every continuation (including an empty one), drop blank physical separators, and terminate every emitted line with LF. Return the empty string for an archive with no headers.
