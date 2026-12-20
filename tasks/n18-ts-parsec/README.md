# Parse trial notebook settings

Implement the parser library in `parsec.ts` and use it to build the configuration reader in `config.ts`. Keep `api.ts`, the config and tests intact. Run `node visible.mjs`. No packages.

## Parser library

Use the exported signatures in the starter and result shapes in `api.ts`. A parser is a function from `(source, at)` to a success with a value and next offset or a failure with an offset and expected labels. Offsets here are zero-based UTF-16 indices, measured from the beginning of the original string. A parser starts at a valid offset and never moves backwards. Library parsers consume no implicit whitespace.

- `literal(token, label)` matches exactly. It returns the token, including for an empty match. On mismatch or premature EOF, fail at the first differing code unit with `[label]`.
- `seq(p,q)` runs both in order and returns their values as a pair. Propagate the first failure encountered, without running later steps. `map(p,f)` transforms a success value once and propagates failures untouched.
- `choice(...ps)` tries alternatives from the same start, including after a partial failure. Return the first success. If all fail, retain the greatest failure offset, combining **only** labels from failures at that offset. Remove duplicates and sort by JS string order. Empty choice fails at the start with no labels.
- `many(p)` collects consecutive advancing successes. A failure exactly at the current iteration start ends repetition successfully. A failure deeper into that iteration propagates. A zero-width success ends repetition without including its value.

## Configuration grammar

~~~text
document = entry*
entry    = NAME "=" value ";" | NAME "{" entry* "}"
value    = STRING | INTEGER | "on" | "off" | "[" (value ("," value)*)? "]"
~~~

Between tokens skip only space, tab, CR, LF and `#` comments through the next CR/LF or EOF. Adjacent tokens need no separating space when their boundaries are unambiguous. NAME starts with Unicode Letter (general category L) or underscore and continues with any Letter, Mark (category M), underscore or ASCII digit. Scan maximal names, including when recognizing the two Boolean words. Keywords can be names in name position. INTEGER is an optional minus and one or more maximal ASCII digits. Leading zeros are valid, and all integer magnitudes in inputs are safe. Use JS `Number` conversion, including negative zero. STRING is double-quoted. Within it accept `\\`, `\"`, `\n` and `\t`, with their usual decoded values. All other characters except raw CR/LF, quote and backslash are literal.

`entry: Parser<Entry>` parses **one** entry starting at any supplied offset, skipping leading trivia and stopping immediately after its closing `;` or `}`. `parseConfig(source): DocumentResult` consumes the entire document including surrounding trivia. Return the ordered tree defined in `api.ts`. Keep duplicate names and exact spelling. Lists yield arrays, integers numbers, and `on/off` booleans. For example `眼球 { skip = [off, -1]; }` has one section containing a single field with value `[false, -1]`.

## Diagnostics

Produce a single error at the first offending token start after trivia, or EOF. Labels below are literal strings. For public parser failures and messages, deduplicate and sort expectation sets by JS string order.

| Context | Expected labels |
|---|---|
| Top-level entry or start of standalone entry | `name` |
| Between section entries, including EOF inside a section | `name` and `}` |
| After a name | `=` and `{` |
| Start of a value (also after a list comma) | `[`, `integer`, `off`, `on`, `string` |
| Immediately inside a newly opened list | the value labels plus `]` |
| After a list element | `,` and `]` |
| After an assignment value | `;` |

Once a value has begun with a quote, minus or opening bracket, report the more specific internal error. A minus without an immediately following digit fails **after the minus**, expecting `digit`. A raw CR/LF or EOF in a string expects `quote` at that position. A bad escape (including EOF after a backslash) expects `escape` at the character after the slash. An unknown bare word in value position fails at its beginning. Valid Boolean and integer tokens leave subsequent punctuation or unrelated tokens for the enclosing production.

The document wrapper returns `{ok:false,message:"LINE:COLUMN expected LABELS"}`, joining labels with `" | "`. Line and column are one-based. CRLF counts as one line break, lone CR and LF also break lines. Column counts Unicode code points, with tabs and combining marks each counting one. For example `𠮷 = on ?` fails with `1:8 expected ;`.
